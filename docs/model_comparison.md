# Model Comparison & Evaluation

**Evaluation Date**: September 19, 2026
**Target**: LOWEST-COST MODEL THAT ACTUALLY PASSES Mandi Mitra's correctness + structured-output + grounding + Hindi requirements.

## Final Selection: GLM 4.7 Flash (`zai.glm-4.7-flash`)

After an extensive benchmark of multiple models on Amazon Bedrock, **GLM 4.7 Flash** was selected as the provisional production model.

### Verification Results
The model passed all strict criteria during the real AWS end-to-end execution:
- ✅ **Structured Output**: Successfully mapped generation to the JSON schema constraint via `outputConfig.textFormat`.
- ✅ **Grounding Validation**: Passed rigorous regex constraints verifying that the model did not hallucinate new prices, locations, or unsupported percentages.
- ✅ **Hindi Output Test**: Correctly identified and outputted reasoning in Hindi.
- ✅ **Real Deployed E2E**: Succeeded without failure inside the actual Step Functions pipeline.

**Conclusion**: GLM 4.7 Flash is locked as the production model for the backend AI reasoning layer.
