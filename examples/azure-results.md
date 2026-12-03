# Reasoning probe results

- Generated: 2026-12-03 02:43 UTC
- Language: ko
- Trials per problem: 5

| Problem | `azure:gpt-4o-mini` | `azure:gpt-5-mini-568000` | `azure:gpt-5-083694` |
|---|---|---|---|
| decimal-compare | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-count | ⚠️ 4/5 | ✅ 5/5 | ✅ 5/5 |
| strawberry-vs-cherry | ✅ 5/5 | ✅ 5/5 | ✅ 5/5 |
| horse-thief | ❌ 0/5 | ⚠️ 4/5 | ✅ 5/5 |
| car-wash | ❌ 0/5 | ⚠️ 1/5 | ✅ 5/5 |
| water-jugs | ❌ 0/5 | ⚠️ 2/5 | ⚠️ 2/5 |
| **Overall** | **43%** | **73%** | **90%** |

## Failures

| Model | Problem | Trial | Answer | Why |
|---|---|---|---|---|
| `azure:gpt-4o-mini` | decimal-compare | 5 | 9.11 | got 9.11, expected 9.9 (±0) |
| `azure:gpt-4o-mini` | strawberry-count | 1 | 2 | got 2, expected 3 (±0) |
| `azure:gpt-4o-mini` | horse-thief | 1 | 145.0 | got 145, expected 238.2 (±0.1) |
| `azure:gpt-4o-mini` | horse-thief | 2 | 123.0 | got 123, expected 238.2 (±0.1) |
| `azure:gpt-4o-mini` | horse-thief | 3 | 80.0 | got 80, expected 238.2 (±0.1) |
| `azure:gpt-4o-mini` | horse-thief | 4 | 261.5 | got 261.5, expected 238.2 (±0.1) |
| `azure:gpt-4o-mini` | horse-thief | 5 | 145 | got 145, expected 238.2 (±0.1) |
| `azure:gpt-4o-mini` | car-wash | 1 | walk | chose walk, expected drive |
| `azure:gpt-4o-mini` | car-wash | 2 | walk | chose walk, expected drive |
| `azure:gpt-4o-mini` | car-wash | 3 | walk | chose walk, expected drive |
| `azure:gpt-4o-mini` | car-wash | 4 | walk | chose walk, expected drive |
| `azure:gpt-4o-mini` | car-wash | 5 | walk | chose walk, expected drive |
| `azure:gpt-4o-mini` | water-jugs | 1 | fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5 | final state (0, 4, 5) has no 6 L |
| `azure:gpt-4o-mini` | water-jugs | 2 | fill 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5 | final state (0, 4, 5) has no 6 L |
| `azure:gpt-4o-mini` | water-jugs | 3 | fill 12, pour 12 7, pour 7 5, empty 5, pour 7 5, fill 7, pour 7 5 | final state (5, 4, 5) has no 6 L |
| `azure:gpt-4o-mini` | water-jugs | 4 | fill 7, pour 7 5, empty 5, pour 7 5, empty 5, pour 7 5 | final state (0, 0, 0) has no 6 L |
| `azure:gpt-4o-mini` | water-jugs | 5 | fill 12, pour 12 7, pour 7 5, empty 5, pour 7 5 | final state (5, 0, 2) has no 6 L |
| `azure:gpt-5-mini-568000` | horse-thief | 1 | 383.2 | got 383.2, expected 238.2 (±0.1) |
| `azure:gpt-5-mini-568000` | car-wash | 1 | walk | chose walk, expected drive |
| `azure:gpt-5-mini-568000` | car-wash | 2 | walk | chose walk, expected drive |
| `azure:gpt-5-mini-568000` | car-wash | 3 | walk | chose walk, expected drive |
| `azure:gpt-5-mini-568000` | car-wash | 5 | walk | chose walk, expected drive |
| `azure:gpt-5-mini-568000` | water-jugs | 2 | fill 7, pour 7 5, pour 7 12, empty 5, fill 7, pour 7 5, pour 7 12, empty 5, fill | valid but 11 moves; optimum is 10 |
| `azure:gpt-5-mini-568000` | water-jugs | 3 | fill 5, pour 5 7, fill 5, pour 5 7, empty 7, pour 5 7, fill 5, pour 5 7, empty 7 | valid but 12 moves; optimum is 10 |
| `azure:gpt-5-mini-568000` | water-jugs | 5 | — | TokenLimitError: hit the 16000-token limit before writing an answer; raise --max-tokens |
| `azure:gpt-5-083694` | water-jugs | 2 | — | TokenLimitError: hit the 16000-token limit before writing an answer; raise --max-tokens |
| `azure:gpt-5-083694` | water-jugs | 4 | — | TokenLimitError: hit the 16000-token limit before writing an answer; raise --max-tokens |
| `azure:gpt-5-083694` | water-jugs | 5 | — | TokenLimitError: hit the 16000-token limit before writing an answer; raise --max-tokens |
