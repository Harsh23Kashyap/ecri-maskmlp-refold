# Paper selection: Eshed Ohn-Bar, Boston University

Checked 2026-12-02. Speed-first shortlist: 2 candidates from his lab's own publication list (https://eshed1.github.io/), taken in order. The first one to pass the feasibility gate is chosen. Gate: runs on a CPU-only Apple laptop with free pip tools and public data, with the primary experiment plus its clean rerun estimated under 30 minutes.

## Candidate 1: Scalable Early Childhood Reading Performance Prediction

- Venue and year: NeurIPS 2024, Track on Datasets and Benchmarks (stated on page 1 of the arXiv PDF). DOI https://doi.org/10.52202/079017-2337.
- Authors: Zhongkai Shangguan, Zanming Huang, Eshed Ohn-Bar, Ola Ozernov-Palchik, Derek Kosty, Michael Stoolmiller, Hank Fien. Ohn-Bar is third of seven, affiliation Boston University. Six of the seven authors list Boston University (Ozernov-Palchik also MIT); Kosty is at Oregon Research Institute. The first author is a current PhD student in his lab and the second a past lab member, per the lab team list.
- Open-access URL: https://arxiv.org/abs/2412.10401 (v1, 5 Dec 2024, arXiv non-exclusive distribution license). OpenReview: https://openreview.net/forum?id=FI89ORf7YH (its PDF returned HTTP 403 to a script).
- Code: https://github.com/ecri-data/ECRI-Dataset at commit 7168d48d463ae92e58132d4c000611569cb59bba. The README says the repository holds "the data and code", but this commit holds data, a Croissant metadata file and README figures, with no training or model code.
- Data: the same repository, LICENSE file is Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (the paper's checklist says CC BY-NC). ECRI/ECRIDataSet.csv has 6,803 rows and 30 columns; 946 rows carry both binary targets (word identification and word attack). Download size 7.4 MB for the whole clone.

### Feasibility gate (candidate 1)
- Authorship: pass. Verified on the arXiv v1 title page and the project page https://ecri-data.github.io/.
- Access: pass. arXiv v1 PDF downloaded, 17 pages.
- Artifact: pass with a caveat. No author code is released. The Table 1 baselines (logistic regression, XGBoost, LightGBM, MLP) run from pip wheels (scikit-learn, xgboost, lightgbm, torch CPU). MaskMLP is short enough to reimplement from Sections 4.2 and 5 (masked inputs set to -1, 25% of observed variables masked, cosine embedding loss, three-layer MLP with hidden size 64, then a classification head with binary cross-entropy).
- Data: pass. Public, CC BY-NC-SA 4.0, under 10 MB.
- Compute fit: pass, by estimate only. The paper used one RTX 3090 GPU, but the labeled set is 946 rows by 16 inputs and the models are small. Estimated under 5 minutes per full run on a laptop CPU and under 15 minutes with the clean rerun. Not yet measured.
- Scale: pass. The full dataset fits, so no down-scaling is needed and the reported effect is tested at the paper's own scale.

### Substance scores (candidate 1)
- Scientific value: 17 of 30. A new public dataset for a task with few public datasets, plus a simple pre-training method. On word identification over all students, the reported MaskMLP accuracy gain over the best MLP baseline is 0.0001 on the school split and 0.0030 on the student split; the gains on the intervention subgroup are larger (0.0165 and 0.0355).
- Centrality: 14 of 25. He is third of seven authors and his students lead it, but it sits outside his driving and assistive-navigation core.
- Headroom: 16 of 20. Table 1 has no error bars (the checklist answers "No"), and with 946 labeled rows split 5 ways each test fold holds about 189 students. Whether the method ranking survives fold and seed variation is an open, cheap question.
- Scale invariance: 15 of 15. Runs at full scale.
- Application and fit: 6 of 10. Human-centred machine learning with fairness breakdowns, on released data; not autonomous driving.
- Total: 68 of 100.

## Candidate 2: Motion Diversification Networks

- Venue and year: CVPR 2024.
- Authors: Hee Jae Kim and Eshed Ohn-Bar, both Boston University (project page https://mdncvpr.github.io/). Ohn-Bar is the senior and only other author.
- Open-access URL: https://openaccess.thecvf.com/content/CVPR2024/papers/Kim_Motion_Diversification_Networks_CVPR_2024_paper.pdf (not downloaded).
- Code: none found. The project page's "Code" and "DenseCity Dataset" links both point to the paper PDF.
- Data: Human3.6M, HPS, 3DPW and the DenseCity dataset per the project page; no license checked because the gate failed first.

### Feasibility gate (candidate 2)
- Authorship: pass (project page).
- Artifact: fail. No released code or model outputs.
- Compute fit: fail by estimate. Training a transformer-based 3D motion generator is GPU work, and Human3.6M needs registration.
- Substance scores: not scored, since the gate failed first.

## Chosen paper

Chosen paper: Scalable Early Childhood Reading Performance Prediction (Shangguan et al., NeurIPS 2024 Datasets and Benchmarks, arXiv 2412.10401v1).

Why it won: it was the first of the 2 shortlisted candidates to pass the gate. The data is public with a readable license, the whole experiment fits on a laptop CPU at full scale, and Table 1 leaves a concrete question open: the reported ranking of MaskMLP over the MLP baselines comes from 5 folds of about 189 test students each, with no error bars. Caveat carried forward: no author code exists, so MaskMLP is a reimplementation from the paper's text and any gap to Table 1 may come from details the paper does not give (optimizer, learning rate, epochs, fold assignment).
