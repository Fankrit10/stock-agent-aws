import * as cdk from "aws-cdk-lib";
import { Construct } from "constructs";
import type { EnvironmentConfig } from "./environment-config";
import { S3Module } from "./modules/s3";
import { EcrModule } from "./modules/ecr";
import { IamModule } from "./modules/iam";
import { CognitoModule } from "./modules/cognito";
import { EcsModule } from "./modules/ecs";
import { MonitoringModule } from "./modules/monitoring";
import { SecretsModule } from "./modules/secrets";

export interface StockAgentStackProps extends cdk.StackProps {
  dataStackName: string;
  envConfig: EnvironmentConfig;
}

/**
 * Stack principal para Stock Agent AWS.
 * 
 * Recursos creados:
 * - S3: Bucket para documentos y artifacts
 * - ECR: Repositorio para imagen Docker de FastAPI
 * - IAM: Roles para ECS, Bedrock, OpenSearch
 * - Cognito: User Pool para autenticación
 * - ECS Fargate: Servicio FastAPI con ALB
 * - Monitoring: CloudWatch Dashboard y Alarms
 * - Secrets Manager: Configuración de Langfuse y otros secretos
 */
export class StockAgentStack extends cdk.Stack {
  public readonly s3Module: S3Module;
  public readonly ecrModule: EcrModule;
  public readonly iamModule: IamModule;
  public readonly cognitoModule: CognitoModule;
  public readonly ecsModule: EcsModule;
  public readonly monitoringModule: MonitoringModule;
  public readonly secretsModule: SecretsModule;

  constructor(scope: Construct, id: string, props: StockAgentStackProps) {
    super(scope, id, props);

    const { dataStackName, envConfig } = props;

    // Tags
    cdk.Tags.of(this).add("Project", `stock-agent-${envConfig.deploymentEnvironment}`);
    cdk.Tags.of(this).add("Environment", envConfig.deploymentEnvironment);
    cdk.Tags.of(this).add("Stack", dataStackName);
    cdk.Tags.of(this).add("ManagedBy", "cdk");

    // S3: Bucket para documentos
    this.s3Module = new S3Module(this, "S3", { 
      stackName: dataStackName 
    });

    // ECR: Repositorio para imagen Docker
    this.ecrModule = new EcrModule(this, "Ecr", { 
      stackName: dataStackName 
    });

    // IAM: Roles para ECS, Bedrock, OpenSearch
    this.iamModule = new IamModule(this, "Iam", {
      stackName: dataStackName,
      bucket: this.s3Module.bucket,
    });

    // Cognito: User Pool para autenticación
    this.cognitoModule = new CognitoModule(this, "Cognito", {
      stackName: dataStackName,
      userPoolName: envConfig.cognito.userPoolName,
      clientName: envConfig.cognito.clientName,
    });

    // Secrets Manager: Configuración centralizada
    this.secretsModule = new SecretsModule(this, "Secrets", {
      stackName: dataStackName,
      environment: envConfig.deploymentEnvironment,
    });

    // ECS Fargate: API FastAPI
    this.ecsModule = new EcsModule(this, "Ecs", {
      stackName: dataStackName,
      repository: this.ecrModule.repository,
      executionRole: this.iamModule.ecsExecutionRole,
      taskRole: this.iamModule.ecsTaskRole,
      environment: envConfig.deploymentEnvironment,
      cpu: envConfig.ecs.cpu,
      memory: envConfig.ecs.memory,
      desiredCount: envConfig.ecs.desiredCount,
      userPool: this.cognitoModule.userPool,
      userPoolClient: this.cognitoModule.userPoolClient,
      langfuseSecret: this.secretsModule.langfuseSecret,
      bedrockModelId: process.env.BEDROCK_MODEL_ID || "anthropic.claude-3-5-sonnet-20241022-v2:0",
    });

    // Grant ECS execution role access to read Langfuse secret
    this.secretsModule.langfuseSecret.grantRead(this.iamModule.ecsExecutionRole);

    // Monitoring: CloudWatch Dashboard y Alarms
    this.monitoringModule = new MonitoringModule(this, "Monitoring", {
      stackName: dataStackName,
      deploymentEnvironment: envConfig.deploymentEnvironment,
      alertEmail: envConfig.alertEmail,
      ecsService: this.ecsModule.service,
      alb: this.ecsModule.alb,
    });

    // Outputs
    new cdk.CfnOutput(this, "S3BucketName", {
      value: this.s3Module.bucket.bucketName,
      description: "Nombre del bucket S3 para documentos",
    });

    new cdk.CfnOutput(this, "EcrRepositoryUri", {
      value: this.ecrModule.repository.repositoryUri,
      description: "URI del repositorio ECR",
    });

    new cdk.CfnOutput(this, "CognitoUserPoolId", {
      value: this.cognitoModule.userPool.userPoolId,
      description: "ID del User Pool de Cognito",
    });

    new cdk.CfnOutput(this, "CognitoClientId", {
      value: this.cognitoModule.userPoolClient.userPoolClientId,
      description: "ID del Client de Cognito",
    });

    new cdk.CfnOutput(this, "ApiUrl", {
      value: `http://${this.ecsModule.alb.loadBalancerDnsName}`,
      description: "URL del API Load Balancer",
    });

    new cdk.CfnOutput(this, "CloudWatchDashboardUrl", {
      value: `https://console.aws.amazon.com/cloudwatch/home?region=${cdk.Stack.of(this).region}#dashboards:name=${this.monitoringModule.dashboard.dashboardName}`,
      description: "URL del dashboard de CloudWatch",
    });

    const region = cdk.Stack.of(this).region;

    new cdk.CfnOutput(this, "DockerPushCommands", {
      value: [
        `aws ecr get-login-password --region ${region} | docker login --username AWS --password-stdin ${this.ecrModule.repository.repositoryUri}`,
        `docker build -t ${dataStackName} .`,
        `docker tag ${dataStackName}:latest ${this.ecrModule.repository.repositoryUri}:latest`,
        `docker push ${this.ecrModule.repository.repositoryUri}:latest`,
      ].join("\n"),
      description: "Comandos para subir la imagen Docker a ECR",
    });
  }
}
