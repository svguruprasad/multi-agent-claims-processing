"""CDK stack for the claims processing Step Functions workflow."""

import json
from pathlib import Path

from aws_cdk import (
    Duration,
    Stack,
    aws_apigateway as apigw,
    aws_iam as iam,
    aws_sns as sns,
    aws_stepfunctions as sfn,
)
from constructs import Construct


class ClaimsProcessingStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # SNS topics for workflow outcomes
        approval_topic = sns.Topic(self, "ApprovalTopic", display_name="Claims approved for payout")
        review_topic = sns.Topic(self, "ReviewTopic", display_name="Claims flagged for human review")
        error_topic = sns.Topic(self, "ErrorTopic", display_name="Claims processing errors")

        # IAM role for Step Functions
        sfn_role = iam.Role(
            self,
            "ClaimsWorkflowRole",
            assumed_by=iam.ServicePrincipal("states.amazonaws.com"),
        )
        sfn_role.add_to_policy(
            iam.PolicyStatement(
                actions=["bedrock-agentcore:InvokeAgent"],
                resources=["*"],
            )
        )
        sfn_role.add_to_policy(
            iam.PolicyStatement(
                actions=["sns:Publish"],
                resources=[
                    approval_topic.topic_arn,
                    review_topic.topic_arn,
                    error_topic.topic_arn,
                ],
            )
        )

        # Load ASL definition
        asl_path = Path(__file__).parent.parent / "workflow" / "claims_workflow.asl.json"
        asl_body = json.loads(asl_path.read_text())

        # State machine
        state_machine = sfn.CfnStateMachine(
            self,
            "ClaimsWorkflow",
            state_machine_name="claims-processing-workflow",
            definition=asl_body,
            role_arn=sfn_role.role_arn,
            state_machine_type="STANDARD",
        )

        # API Gateway to trigger the workflow
        api = apigw.RestApi(
            self,
            "ClaimsApi",
            rest_api_name="Claims Processing API",
            description="Accepts claim submissions and starts the processing workflow",
        )

        api_role = iam.Role(
            self,
            "ApiGatewayRole",
            assumed_by=iam.ServicePrincipal("apigateway.amazonaws.com"),
        )
        api_role.add_to_policy(
            iam.PolicyStatement(
                actions=["states:StartExecution"],
                resources=[state_machine.attr_arn],
            )
        )

        claims_resource = api.root.add_resource("claims")
        claims_resource.add_method(
            "POST",
            apigw.AwsIntegration(
                service="states",
                action="StartExecution",
                integration_http_method="POST",
                options=apigw.IntegrationOptions(
                    credentials_role=api_role,
                    request_templates={
                        "application/json": json.dumps(
                            {
                                "stateMachineArn": state_machine.attr_arn,
                                "input": "$util.escapeJavaScript($input.body)",
                            }
                        )
                    },
                    integration_responses=[
                        apigw.IntegrationResponse(status_code="200")
                    ],
                ),
            ),
            method_responses=[apigw.MethodResponse(status_code="200")],
        )
