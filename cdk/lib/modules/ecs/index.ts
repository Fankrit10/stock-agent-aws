import * as cdk from "aws-cdk-lib";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as ecs from "aws-cdk-lib/aws-ecs";
import * as ecr from "aws-cdk-lib/aws-ecr";
import * as iam from "aws-cdk-lib/aws-iam";
import * as elbv2 from "aws-cdk-lib/aws-elasticloadbalancingv2";
import * as logs from "aws-cdk-lib/aws-logs";
import * as cognito from "aws-cdk-lib/aws-cognito";
import * as secretsmanager from "aws-cdk-lib/aws-secretsmanager";
import { Construct } from "constructs";

export interface EcsModuleProps {
  stackName: string;
  repository: ecr.Repository;
  executionRole: iam.Role;
  taskRole: iam.Role;
  environment: string;
  cpu: number;
  memory: number;
  desiredCount: number;
  userPool: cognito.UserPool;
  userPoolClient: cognito.UserPoolClient;
  langfuseSecret: secretsmanager.Secret;
  bedrockModelId: string;
}

/**
 * Módulo ECS: Servicio Fargate con ALB para FastAPI.
 */
export class EcsModule extends Construct {
  public readonly cluster: ecs.Cluster;
  public readonly service: ecs.FargateService;
  public readonly alb: elbv2.ApplicationLoadBalancer;
  public readonly taskDefinition: ecs.FargateTaskDefinition;

  constructor(scope: Construct, id: string, props: EcsModuleProps) {
    super(scope, id);

    const {
      stackName,
      repository,
      executionRole,
      taskRole,
      environment,
      cpu,
      memory,
      desiredCount,
      userPool,
      userPoolClient,
      langfuseSecret,
      bedrockModelId,
    } = props;

    // VPC (usar default o crear nueva)
    const vpc = ec2.Vpc.fromLookup(this, "Vpc", {
      isDefault: true,
    });

    // ECS Cluster
    this.cluster = new ecs.Cluster(this, "Cluster", {
      clusterName: `${stackName}-cluster`,
      vpc: vpc,
      containerInsights: true,
    });

    // Task Definition
    this.taskDefinition = new ecs.FargateTaskDefinition(this, "TaskDef", {
      family: `${stackName}-api`,
      cpu: cpu,
      memoryLimitMiB: memory,
      executionRole: executionRole,
      taskRole: taskRole,
    });

    // Log Group
    const logGroup = new logs.LogGroup(this, "LogGroup", {
      logGroupName: `/ecs/${stackName}-api`,
      retention: logs.RetentionDays.ONE_WEEK,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    });

    // Container
    const container = this.taskDefinition.addContainer("ApiContainer", {
      containerName: "api",
      image: ecs.ContainerImage.fromEcrRepository(repository, "latest"),
      logging: ecs.LogDrivers.awsLogs({
        streamPrefix: "api",
        logGroup: logGroup,
      }),
      environment: {
        ENV: environment,
        AWS_REGION: cdk.Stack.of(this).region,
        BEDROCK_MODEL_ID: bedrockModelId,
        BEDROCK_REGION: cdk.Stack.of(this).region,
        COGNITO_USER_POOL_ID: userPool.userPoolId,
        COGNITO_CLIENT_ID: userPoolClient.userPoolClientId,
        COGNITO_REGION: cdk.Stack.of(this).region,
      },
      secrets: {
        LANGFUSE_PUBLIC_KEY: ecs.Secret.fromSecretsManager(langfuseSecret, "public_key"),
        LANGFUSE_SECRET_KEY: ecs.Secret.fromSecretsManager(langfuseSecret, "secret_key"),
        LANGFUSE_HOST: ecs.Secret.fromSecretsManager(langfuseSecret, "host"),
      },
      healthCheck: {
        command: ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"],
        interval: cdk.Duration.seconds(30),
        timeout: cdk.Duration.seconds(5),
        retries: 3,
        startPeriod: cdk.Duration.seconds(60),
      },
    });

    container.addPortMappings({
      containerPort: 8000,
      protocol: ecs.Protocol.TCP,
    });

    // Security Group para ECS
    const ecsSecurityGroup = new ec2.SecurityGroup(this, "EcsSecurityGroup", {
      vpc: vpc,
      description: "Security group for ECS tasks",
      allowAllOutbound: true,
    });

    // Fargate Service
    this.service = new ecs.FargateService(this, "Service", {
      serviceName: `${stackName}-api`,
      cluster: this.cluster,
      taskDefinition: this.taskDefinition,
      desiredCount: desiredCount,
      assignPublicIp: true,
      securityGroups: [ecsSecurityGroup],
      healthCheckGracePeriod: cdk.Duration.seconds(60),
    });

    // Application Load Balancer
    this.alb = new elbv2.ApplicationLoadBalancer(this, "Alb", {
      loadBalancerName: `${stackName}-alb`,
      vpc: vpc,
      internetFacing: true,
    });

    // ALB Security Group
    this.alb.connections.allowFromAnyIpv4(ec2.Port.tcp(80), "Allow HTTP traffic");

    // Target Group
    const targetGroup = new elbv2.ApplicationTargetGroup(this, "TargetGroup", {
      targetGroupName: `${stackName}-tg`,
      vpc: vpc,
      port: 8000,
      protocol: elbv2.ApplicationProtocol.HTTP,
      targetType: elbv2.TargetType.IP,
      healthCheck: {
        path: "/health",
        interval: cdk.Duration.seconds(30),
        timeout: cdk.Duration.seconds(5),
        healthyThresholdCount: 2,
        unhealthyThresholdCount: 3,
      },
      deregistrationDelay: cdk.Duration.seconds(30),
    });

    // Add service to target group
    this.service.attachToApplicationTargetGroup(targetGroup);

    // Listener
    this.alb.addListener("HttpListener", {
      port: 80,
      protocol: elbv2.ApplicationProtocol.HTTP,
      defaultTargetGroups: [targetGroup],
    });

    // Allow ALB to reach ECS tasks
    ecsSecurityGroup.addIngressRule(
      ec2.Peer.securityGroupId(this.alb.connections.securityGroups[0].securityGroupId),
      ec2.Port.tcp(8000),
      "Allow traffic from ALB"
    );

    cdk.Tags.of(this.cluster).add("Name", `${stackName}-cluster`);
    cdk.Tags.of(this.service).add("Name", `${stackName}-api`);
    cdk.Tags.of(this.alb).add("Name", `${stackName}-alb`);
  }
}
