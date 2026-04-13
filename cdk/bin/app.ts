#!/usr/bin/env node
import * as cdk from "aws-cdk-lib";
import { StockAgentStack } from "../lib/stock-agent-stack";
import { ENVIRONMENTS } from "../lib/environment-config";
import { getStackName } from "../lib/stack-name";
import * as dotenv from "dotenv";
import * as path from "path";

// Load .env file from parent directory
dotenv.config({ path: path.resolve(__dirname, "../../.env") });

const app = new cdk.App();

const account = process.env.CDK_DEFAULT_ACCOUNT || app.node.tryGetContext('account');
const targetEnv = process.env.ENV || 'dev';

// Filter to only deploy the environment specified in .env
const envConfig = ENVIRONMENTS.find(cfg => cfg.deploymentEnvironment === targetEnv);

if (!envConfig) {
  throw new Error(`Environment '${targetEnv}' not found in ENVIRONMENTS config. Available: ${ENVIRONMENTS.map(e => e.deploymentEnvironment).join(', ')}`);
}

console.log(`🎯 Deploying environment: ${targetEnv}`);

// Stack name centralizado
const stackName = getStackName(envConfig.deploymentEnvironment, account);

console.log(`🏗️  Stack name: ${stackName}`);

new StockAgentStack(app, `StockAgent${envConfig.id}Stack`, {
  stackName: stackName,
  env: {
    account: account,
    region: envConfig.region,
  },
  dataStackName: stackName,
  envConfig: envConfig,
  description: `Stock Agent AWS — Cognito, ECS, S3, OpenSearch, Monitoring (${envConfig.deploymentEnvironment.toUpperCase()})`,
});

app.synth();
