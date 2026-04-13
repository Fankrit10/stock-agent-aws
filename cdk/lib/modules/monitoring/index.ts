import * as cdk from "aws-cdk-lib";
import * as cloudwatch from "aws-cdk-lib/aws-cloudwatch";
import * as ecs from "aws-cdk-lib/aws-ecs";
import * as elbv2 from "aws-cdk-lib/aws-elasticloadbalancingv2";
import * as sns from "aws-cdk-lib/aws-sns";
import * as subscriptions from "aws-cdk-lib/aws-sns-subscriptions";
import * as actions from "aws-cdk-lib/aws-cloudwatch-actions";
import { Construct } from "constructs";

export interface MonitoringModuleProps {
  stackName: string;
  deploymentEnvironment: string;
  alertEmail?: string;
  ecsService: ecs.FargateService;
  alb: elbv2.ApplicationLoadBalancer;
}

/**
 * Módulo Monitoring: CloudWatch Dashboard y Alarms.
 */
export class MonitoringModule extends Construct {
  public readonly dashboard: cloudwatch.Dashboard;
  public readonly alarmTopic?: sns.Topic;

  constructor(scope: Construct, id: string, props: MonitoringModuleProps) {
    super(scope, id);

    const { stackName, deploymentEnvironment, alertEmail, ecsService, alb } = props;

    // SNS Topic para alertas (si se proporciona email)
    if (alertEmail) {
      this.alarmTopic = new sns.Topic(this, "AlarmTopic", {
        topicName: `${stackName}-alarms`,
        displayName: `Stock Agent ${deploymentEnvironment.toUpperCase()} Alarms`,
      });

      this.alarmTopic.addSubscription(
        new subscriptions.EmailSubscription(alertEmail)
      );
    }

    // CloudWatch Dashboard
    this.dashboard = new cloudwatch.Dashboard(this, "Dashboard", {
      dashboardName: `${stackName}-dashboard`,
    });

    // ECS Service Metrics
    const cpuUtilization = new cloudwatch.Metric({
      namespace: "AWS/ECS",
      metricName: "CPUUtilization",
      dimensionsMap: {
        ServiceName: ecsService.serviceName,
        ClusterName: ecsService.cluster.clusterName,
      },
      statistic: "Average",
      period: cdk.Duration.minutes(5),
    });

    const memoryUtilization = new cloudwatch.Metric({
      namespace: "AWS/ECS",
      metricName: "MemoryUtilization",
      dimensionsMap: {
        ServiceName: ecsService.serviceName,
        ClusterName: ecsService.cluster.clusterName,
      },
      statistic: "Average",
      period: cdk.Duration.minutes(5),
    });

    // ALB Metrics
    const requestCount = new cloudwatch.Metric({
      namespace: "AWS/ApplicationELB",
      metricName: "RequestCount",
      dimensionsMap: {
        LoadBalancer: alb.loadBalancerFullName,
      },
      statistic: "Sum",
      period: cdk.Duration.minutes(5),
    });

    const targetResponseTime = new cloudwatch.Metric({
      namespace: "AWS/ApplicationELB",
      metricName: "TargetResponseTime",
      dimensionsMap: {
        LoadBalancer: alb.loadBalancerFullName,
      },
      statistic: "Average",
      period: cdk.Duration.minutes(5),
    });

    const httpCodeTarget5xx = new cloudwatch.Metric({
      namespace: "AWS/ApplicationELB",
      metricName: "HTTPCode_Target_5XX_Count",
      dimensionsMap: {
        LoadBalancer: alb.loadBalancerFullName,
      },
      statistic: "Sum",
      period: cdk.Duration.minutes(5),
    });

    // Add widgets to dashboard
    this.dashboard.addWidgets(
      new cloudwatch.GraphWidget({
        title: "ECS CPU & Memory Utilization",
        left: [cpuUtilization],
        right: [memoryUtilization],
        width: 12,
      }),
      new cloudwatch.GraphWidget({
        title: "ALB Request Count",
        left: [requestCount],
        width: 12,
      })
    );

    this.dashboard.addWidgets(
      new cloudwatch.GraphWidget({
        title: "ALB Response Time",
        left: [targetResponseTime],
        width: 12,
      }),
      new cloudwatch.GraphWidget({
        title: "ALB 5xx Errors",
        left: [httpCodeTarget5xx],
        width: 12,
      })
    );

    // Alarms
    if (this.alarmTopic) {
      // High CPU Alarm
      const cpuAlarm = new cloudwatch.Alarm(this, "HighCpuAlarm", {
        alarmName: `${stackName}-high-cpu`,
        metric: cpuUtilization,
        threshold: 80,
        evaluationPeriods: 2,
        comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
        treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
      });
      cpuAlarm.addAlarmAction(new actions.SnsAction(this.alarmTopic));

      // High Memory Alarm
      const memoryAlarm = new cloudwatch.Alarm(this, "HighMemoryAlarm", {
        alarmName: `${stackName}-high-memory`,
        metric: memoryUtilization,
        threshold: 80,
        evaluationPeriods: 2,
        comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
        treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
      });
      memoryAlarm.addAlarmAction(new actions.SnsAction(this.alarmTopic));

      // High 5xx Errors Alarm
      const errorAlarm = new cloudwatch.Alarm(this, "High5xxAlarm", {
        alarmName: `${stackName}-high-5xx-errors`,
        metric: httpCodeTarget5xx,
        threshold: 10,
        evaluationPeriods: 1,
        comparisonOperator: cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
        treatMissingData: cloudwatch.TreatMissingData.NOT_BREACHING,
      });
      errorAlarm.addAlarmAction(new actions.SnsAction(this.alarmTopic));
    }

    cdk.Tags.of(this.dashboard).add("Name", `${stackName}-dashboard`);
  }
}
