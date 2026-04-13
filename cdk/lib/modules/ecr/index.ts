import * as cdk from "aws-cdk-lib";
import * as ecr from "aws-cdk-lib/aws-ecr";
import { Construct } from "constructs";

export interface EcrModuleProps {
  stackName: string;
}

/**
 * Módulo ECR: Repositorio para imagen Docker de FastAPI.
 */
export class EcrModule extends Construct {
  public readonly repository: ecr.Repository;

  constructor(scope: Construct, id: string, props: EcrModuleProps) {
    super(scope, id);

    const { stackName } = props;

    this.repository = new ecr.Repository(this, "ApiRepository", {
      repositoryName: `${stackName}-api`,
      imageScanOnPush: true,
      imageTagMutability: ecr.TagMutability.MUTABLE,
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      lifecycleRules: [
        {
          description: "Keep last 10 images",
          maxImageCount: 10,
          rulePriority: 1,
        },
      ],
    });

    cdk.Tags.of(this.repository).add("Name", `${stackName}-api`);
  }
}
