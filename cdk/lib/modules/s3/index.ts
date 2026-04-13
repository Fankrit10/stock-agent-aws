import * as cdk from "aws-cdk-lib";
import * as s3 from "aws-cdk-lib/aws-s3";
import { Construct } from "constructs";

export interface S3ModuleProps {
  stackName: string;
}

/**
 * Módulo S3: Bucket para documentos y artifacts.
 */
export class S3Module extends Construct {
  public readonly bucket: s3.Bucket;

  constructor(scope: Construct, id: string, props: S3ModuleProps) {
    super(scope, id);

    const { stackName } = props;

    this.bucket = new s3.Bucket(this, "DocumentsBucket", {
      bucketName: `${stackName}-documents`,
      versioned: true,
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      removalPolicy: cdk.RemovalPolicy.RETAIN,
      lifecycleRules: [
        {
          id: "DeleteOldVersions",
          noncurrentVersionExpiration: cdk.Duration.days(90),
          enabled: true,
        },
      ],
    });

    cdk.Tags.of(this.bucket).add("Name", `${stackName}-documents`);
  }
}
