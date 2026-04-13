import type { DeploymentEnvironment } from "./environment-config";

/**
 * Genera el nombre del stack de forma consistente.
 * Formato: stock-agent-{env}-{accountId}
 */
export function getStackName(
  environment: DeploymentEnvironment,
  accountId?: string
): string {
  const suffix = accountId ? `-${accountId.slice(-4)}` : "";
  return `stock-agent-${environment}${suffix}`;
}
