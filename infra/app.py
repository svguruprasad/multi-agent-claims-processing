#!/usr/bin/env python3
"""CDK app entry point."""

import aws_cdk as cdk
from stack import ClaimsProcessingStack

app = cdk.App()
ClaimsProcessingStack(app, "ClaimsProcessingStack")
app.synth()
