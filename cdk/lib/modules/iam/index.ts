import * as cdk from "aws-cdk-lib";
import * as iam from "aws-cdk-lib/aws-iam";
import * as s3 from "aws-cdk-lib/aws-s3";
import { Construct } from "constructs";

export interface IamModuleProps {
  stackName: string;
  bucket: s3.Bucket;
}

/**
 * Módulo IAM: Roles para ECS, Bedrock, OpenSearch.
 */
export class IamModule extends Construct {
  public readonly ecsExecutionRole: iam.Role;
  public readonly ecsTaskRole: iam.Role;

  constructor(scope: Construct, id: string, props: IamModuleProps) {
    super(scope, id);

    const { stackName, bucket } = props;

    // ECS Execution Role (para pull de imagen ECR y logs)
    this.ecsExecutionRole = new iam.Role(this, "EcsExecutionRole", {
      roleName: `${stackName}-ecs-execution-role`,
      assumedBy: new iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName(
          "service-role/AmazonECSTaskExecutionRolePolicy"
        ),
      ],
    });

    // ECS Task Role (para acceso a AWS services desde el contenedor)
    this.ecsTaskRole = new iam.Role(this, "EcsTaskRole", {
      roleName: `${stackName}-ecs-task-role`,
      assumedBy: new iam.ServicePrincipal("ecs-tasks.amazonaws.com"),
    });

    // Permisos para S3
    bucket.grantReadWrite(this.ecsTaskRole);

    // Permisos para Bedrock
    this.ecsTaskRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          "bedrock:InvokeModel",
          "bedrock:InvokeModelWithResponseStream",
        ],
        resources: ["*"],
      })
    );

    // Permisos para OpenSearch Serverless
    this.ecsTaskRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          "aoss:APIAccessAll",
        ],
        resources: ["*"],
      })
    );

    // Permisos para Secrets Manager
    this.ecsTaskRole.addToPolicy(
      new iam.PolicyStatement({
        effect: iam.Effect.ALLOW,
        actions: [
          "secretsmanager:GetSecretValue",
        ],
        resources: [`arn:aws:secretsmanager:${cdk.Stack.of(this).region}:${cdk.Stack.of(this).account}:secret:${stackName}/*`],
      })
    );

    cdk.Tags.of(this.ecsExecutionRole).add("Name", `${stackName}-ecs-execution-role`);
    cdk.Tags.of(this.ecsTaskRole).add("Name", `${stackName}-ecs-task-role`);
  }
}
