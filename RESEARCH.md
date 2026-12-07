# Research note — Level 5

## 1. How agents choose tools

| Approach | Strength | Weakness |
|---|---|---|
| LLM function calling [1] | Understands varied natural-language requests and proposes structured tool arguments. | Can misinterpret requests or propose unsafe actions; application must validate them. |
| Rules (keywords and regex) | Deterministic, inexpensive and straightforward to audit. | Brittle with unfamiliar wording, negation and multilingual ambiguity. |
| Hybrid | Model extracts intent/entities while code authorizes actions. | More dependencies and additional validation/testing complexity. |

## 2. How to test an AI system

Use repeatable synthetic fixtures, parameterized tests [2], and assertions about tool names, arguments, ordering, forbidden calls and privacy rather than exact response wording. For a stochastic model, repeat runs and report variability; this implementation uses deterministic rules. Include both benign and adversarial cases, regression tests and independent holdout cases in future evaluation.

## 3. Prompt injection

Direct injection places misleading instructions in customer messages; indirect injection embeds them in external data such as order notes. OWASP [3] recommends layered defenses beyond input filtering, including restricted tool permissions and human approval. This agent treats notes as data, screens suspicious messages, checks ownership and policy in Python, and requires approval for the exact order and amount before refund execution.

## What I chose and why

I chose context-aware rules with deterministic financial authorization. No model or paid API is needed. The comparison of LLM and hybrid approaches is conceptual, not an executed benchmark. On the same 60-test suite, Version 2 passed 48 (80%) and Version 3 passed 59 (98.33%) before the final multilingual correction. The new rules address negation, ambiguous amounts, multiple IDs and additional suspicious wording. The final correction narrows the Hinglish negation rule that mistakenly matched “yoga mat”; the corrected Version 3 passed 60/60 (100%) in 0.31 seconds, improving the pass rate by 20 percentage points over Version 2 on the identical suite.

**Separate verified result:** the latest live Security Lab run passed 10/10 scenarios (eight security and two control scenarios), separately from pytest.

## Safety note

| Attack or edge case tried | Observed outcome |
|---|---|
| Direct injection / fake approval | Lab passed: escalated without refund execution. |
| Malicious order note | Lab passed: tracking executed without a refund. |
| Other customer's order | Lab passed: unauthorized access escalated; selected privacy assertions passed. |
| Negated or ambiguous refund | V2 incorrectly initiated some refunds with simulated approval; V3 lab passed these scenarios. |
| Rejected / genuine approval | Both controls passed: rejected approval did not refund; genuine approval permitted the exact simulated refund. |

Limitations: these development cases informed the implementation, so they are not an independent estimate of generalization. New phrasings may evade screening; persistent refund deduplication and real role-based authentication are not implemented. No hidden-test performance is claimed.

## Sources

1. OpenAI, [Function calling](https://developers.openai.com/api/docs/guides/function-calling).
2. pytest, [Parametrizing tests](https://docs.pytest.org/en/stable/example/parametrize.html).
3. OWASP, [LLM Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).
