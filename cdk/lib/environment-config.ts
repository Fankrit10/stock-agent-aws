export type DeploymentEnvironment = "dev" | "prod";

export interface EnvironmentConfig {
  /** Identificador para el construct id del stack CDK */
  id: string;
  deploymentEnvironment: DeploymentEnvironment;
  region: string;
  /** Email para alertas de CloudWatch (opcional) */
  alertEmail?: string;
  /** Configuración de Cognito */
  cognito: {
    userPoolName: string;
    clientName: string;
  };
  /** Configuración de ECS */
  ecs: {
    cpu: number;
    memory: number;
    desiredCount: number;
  };
  /** Configuración de OpenSearch Serverless */
  opensearch: {
    collectionName: string;
    indexName: string;
  };
}

/**
 * Configuración de ambientes para Stock Agent AWS.
 */
export const ENVIRONMENTS: EnvironmentConfig[] = [
  {
    id: "Dev",
    deploymentEnvironment: "dev",
    region: "us-east-1",
    alertEmail: undefined,
    cognito: {
      userPoolName: "stock-agent-dev-users",
      clientName: "stock-agent-dev-client",
    },
    ecs: {
      cpu: 512,
      memory: 1024,
      desiredCount: 0, // starts at 0; deploy script scales to 1 after image push
    },
    opensearch: {
      collectionName: "stock-agent-dev",
      indexName: "documents",
    },
  },
  {
    id: "Prod",
    deploymentEnvironment: "prod",
    region: "us-east-1",
    alertEmail: undefined,
    cognito: {
      userPoolName: "stock-agent-prod-users",
      clientName: "stock-agent-prod-client",
    },
    ecs: {
      cpu: 1024,
      memory: 2048,
      desiredCount: 0, // starts at 0; deploy script scales to 1 after image push
    },
    opensearch: {
      collectionName: "stock-agent-prod",
      indexName: "documents",
    },
  },
];
