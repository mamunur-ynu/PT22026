# ML evaluation results

Dataset: 85 hand-labelled reports (`ml-service/data/labeled_tickets.csv`), 22 paraphrased search queries (`ml-service/data/retrieval_queries.csv`).

## 1. Category classification (main category)

- Accuracy: **81.18%**
- Macro precision / recall / F1: **82.89% / 79.48% / 80.37%**
- Sub-category accuracy: **80.00%**

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Building | 0.86 | 0.60 | 0.71 | 10 |
| Classroom Equipment | 1.00 | 0.89 | 0.94 | 9 |
| Electrical | 0.85 | 0.94 | 0.89 | 18 |
| Furniture | 0.80 | 0.80 | 0.80 | 10 |
| Network | 1.00 | 0.80 | 0.89 | 10 |
| Other | 0.42 | 0.62 | 0.50 | 8 |
| Plumbing | 0.89 | 0.80 | 0.84 | 10 |
| Sanitation | 0.82 | 0.90 | 0.86 | 10 |

### Confusion matrix (rows = truth, columns = predicted)

| truth \ predicted | Building | Classroom Equipment | Electrical | Furniture | Network | Other | Plumbing | Sanitation |
|---|---|---|---|---|---|---|---|---|
| **Building** | 6 | 0 | 0 | 1 | 0 | 2 | 1 | 0 |
| **Classroom Equipment** | 0 | 8 | 0 | 0 | 0 | 1 | 0 | 0 |
| **Electrical** | 0 | 0 | 17 | 0 | 0 | 0 | 0 | 1 |
| **Furniture** | 1 | 0 | 0 | 8 | 0 | 1 | 0 | 0 |
| **Network** | 0 | 0 | 1 | 0 | 8 | 1 | 0 | 0 |
| **Other** | 0 | 0 | 2 | 1 | 0 | 5 | 0 | 0 |
| **Plumbing** | 0 | 0 | 0 | 0 | 0 | 1 | 8 | 1 |
| **Sanitation** | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 9 |

## 2. Priority suggestion

- The priority layer is a **rule policy** on top of the predicted category (base priority per sub-category + hazard keywords), not a trained model. The metric that matters for the product is whether emergencies are caught.
- Exact 4-class agreement: **47.06%** (rules deliberately over-escalate, so agreement is lower than urgent recall)
- Urgent precision / recall / F1: **54.17% / 92.86% / 68.42%** (support 14 urgent reports)

| truth \ suggested | low | medium | high | urgent |
|---|---|---|---|---|
| **low** | 2 | 3 | 3 | 2 |
| **medium** | 6 | 16 | 10 | 4 |
| **high** | 2 | 9 | 9 | 5 |
| **urgent** | 0 | 0 | 1 | 13 |

## 3. Duplicate / semantic retrieval

- Index size: 85 reports
- Exact@1: **95.45%**
- Topic@1 (same sub-category): **100.00%**
- Recall@3: **100.00%**
- MRR: **0.970**

| Query | Top-1 result | Score | Exact | Topic |
|---|---|---|---|---|
| socket gives a shock when I plug the charger | The power socket next to my bed sparks when I plug in my cha | 0.6816 | no | yes |
| no power in the whole floor | There is no electricity in the whole second floor since this | 0.7576 | yes | yes |
| lamp above the desk is dark | The light above my desk has been flickering for three days a | 0.7373 | yes | yes |
| corridor tube light broken at night | The tube light in the corridor does not turn on at night so  | 0.7648 | yes | yes |
| wifi keeps dropping in the evening | The wifi in building 4 disconnects every evening between 8 a | 0.7239 | yes | yes |
| no internet in the study room | There is no internet in the study room since yesterday | 0.9254 | yes | yes |
| router red light no connection | The router on the third floor has a red light and nobody can | 0.7627 | yes | yes |
| ceiling dripping water flooding the bathroom | Water is leaking from the ceiling of the bathroom and floodi | 0.8426 | yes | yes |
| tap running and will not close | The tap in the washroom does not stop running | 0.7195 | yes | yes |
| drain blocked standing dirty water | The shower drain is blocked and dirty water is standing in t | 0.7284 | yes | yes |
| no water in building 2 | There is no water supply in building 2 since this morning | 0.8917 | yes | yes |
| bed frame cracked | The bed frame is cracked and the mattress falls through | 0.809 | yes | yes |
| door lock broken cannot close | The dorm door lock is broken and the door does not close pro | 0.79 | yes | yes |
| bin not emptied bad smell | The garbage bin in the corridor has not been emptied for fou | 0.7759 | yes | yes |
| bathroom very dirty not cleaned | The shared bathroom on floor 3 is very dirty and nobody has  | 0.7447 | yes | yes |
| crack in the wall getting bigger | There is a long crack in the wall of room 401 and it is gett | 0.6877 | yes | yes |
| broken window glass wind coming in | The window glass in classroom 205 is broken and the wind com | 0.8268 | yes | yes |
| projector will not start | The projector in classroom 106 does not turn on | 0.7552 | yes | yes |
| microphone screeching noise | The microphone in the lecture hall produces loud noise durin | 0.6258 | yes | yes |
| projector colour pink and dim | The projector image is pink and very dim | 0.9163 | yes | yes |
| elevator stuck between floors | The elevator in building 1 stops between floors and the door | 0.6919 | yes | yes |
| fire extinguisher expired | The fire extinguisher in the corridor has expired in 2024 | 0.7319 | yes | yes |

## 4. Misclassified samples

| Text | Expected | Predicted | Confidence |
|---|---|---|---|
| The extension board provided in the room is burnt and smells of plastic | Electrical | Sanitation | 0.278 |
| I cannot access the university website from the hostel network | Network | Other | 0.17 |
| The ethernet socket in the lab is dead, so the desktop has no network | Network | Electrical | 0.333 |
| There is no water supply in building 2 since this morning | Plumbing | Other | 0.193 |
| The water from the tap is brown and smells bad | Plumbing | Sanitation | 0.394 |
| The study table is wobbling because one leg is loose | Furniture | Other | 0.208 |
| The window handle is broken so the window cannot be closed | Furniture | Building | 0.325 |
| Used masks and bottles are piling up near the entrance of building 5 | Sanitation | Other | 0.189 |
| Part of the roof in the corridor leaks when it rains | Building | Plumbing | 0.373 |
| The floor tiles near the entrance are loose and someone could trip | Building | Other | 0.171 |
| The balcony railing of building 6 is loose and unsafe | Building | Other | 0.188 |
| The door frame of the lab is cracked and the door does not close | Building | Furniture | 0.369 |
| The lab printer shows a paper jam error even after clearing it | Classroom Equipment | Other | 0.133 |
| The bicycle parking area has no lights and bikes were stolen last week | Other | Electrical | 0.245 |
| The gym equipment is rusty and one treadmill belt is torn | Other | Furniture | 0.369 |
| The water dispenser in the library is not heating water | Other | Electrical | 0.239 |
