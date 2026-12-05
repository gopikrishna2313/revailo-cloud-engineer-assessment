# Revailo Cloud Deployment Proof

## Deployment information

- AWS region: us-east-2
- AWS account: 802404875030
- Deployment date: December 3, 2026
- Replay verification date: December 4, 2026
- Terraform: v1.17.3
- DynamoDB table: revailo-takeoff-results
- Lambda: revailo-takeoff-page-worker
- Step Functions: revailo-takeoff-workflow
- Workflow type: STANDARD

## Terraform validation

- terraform init: SUCCESS
- terraform validate: SUCCESS
- Initial plan: 8 resources to add
- Initial deployment: 7 resources created; state machine initially rejected due to unsupported ExecutionType.
- Corrected INLINE Map configuration.
- Final deployment: 1 resource added, 0 changed, 0 destroyed.
- Total resources created: 8.

## First execution

Execution name: revailo-proof-first

Job ID: revailo-proof-20261203

Input:
{"job_id":"revailo-proof-20261203","pages":[1,2,3]}

Execution status: SUCCEEDED

Expected and returned results:

| Page | Area (sq ft) |
|---|---:|
| 1 | 10 |
| 2 | 20 |
| 3 | 30 |

## DynamoDB verification after first execution

Query method: Query by job_id using consistent read.

- Count: 3
- ScannedCount: 3
- Stored areas: 10, 20, 30 sq ft

## Replay verification

Execution name: revailo-proof-replay

Same job ID: revailo-proof-20261203

Same pages: [1, 2, 3]

Execution status: SUCCEEDED

DynamoDB query after replay:

- Count: 3
- ScannedCount: 3
- Stored areas: 10, 20, 30 sq ft

Conclusion: Replaying the same job with a new execution name did not create duplicate page records or change the deterministic results.

## Cleanup evidence

PENDING — Terraform destroy and verification that all created resources are removed.

## Remaining limitations and next checks

- The Lambda calculates area using the assessment's deterministic rule: page_no * 10.
- The DynamoDB conditional write prevents duplicate keys and verifies existing values.
- The Step Functions Map has MaxConcurrency set to 10. This is per execution, not an account-wide concurrency limit across multiple executions or environments.
- The deployment has not yet been verified under concurrent executions.
- Cleanup and final resource verification completed; see evidence below.

## Cleanup verification

Cleanup date/time: 2026-12-05 00:13:58 UTC.

Terraform destroy result:
- `Destroy complete! Resources: 8 destroyed.`
- `terraform state list`: no resources listed.
- `terraform output`: no outputs found after destruction.

Direct AWS verification in us-east-2:
- Step Functions: `StateMachineDoesNotExist`.
- Lambda: `ResourceNotFoundException`.
- DynamoDB: `ResourceNotFoundException`.
- Lambda IAM role: `NoSuchEntity`.
- Step Functions IAM role: `NoSuchEntity`.
- CloudWatch log group: `logGroups: []`.

Conclusion: All eight Terraform-managed deployment resources were destroyed and the named AWS resources were confirmed absent.
