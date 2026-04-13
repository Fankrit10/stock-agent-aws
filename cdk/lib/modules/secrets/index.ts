import * as cdk from "aws-cdk-lib";
import * as secretsmanager from "aws-cdk-lib/aws-secretsmanager";
import { Construct } from "constructs";

export interface SecretsModuleProps {
  stackName: string;
  environment: string;
}

/**
 * Módulo Secrets Manager: Configuración de Langfuse y otros secretos.
 */
export class SecretsModule extends Construct {
  public readonly langfuseSecret: secretsmanager.Secret;

  constructor(scope: Construct, id: string, props: SecretsModuleProps) {
    super(scope, id);

    const { stackName, environment } = props;

    // Secret para Langfuse
    this.langfuseSecret = new secretsmanager.Secret(this, "LangfuseSecret", {
      secretName: `${stackName}/langfuse`,
      description: "Langfuse API keys for observability",
      generateSecretString: {
        secretStringTemplate: JSON.stringify({
          public_key: "REPLACE_WITH_YOUR_LANGFUSE_PUBLIC_KEY",
          secret_key: "REPLACE_WITH_YOUR_LANGFUSE_SECRET_KEY",
          host: "https://cloud.langfuse.com",
        }),
        generateStringKey: "placeholder",
      },
    });

    cdk.Tags.of(this.langfuseSecret).add("Name", `${stackName}-langfuse`);
  }
}
