AllergyGuard: Local Vision Deployment and Exploratory Benchmark
Date: 11 December 2026
Status: Local inference runtime verified; application integration and accuracy validation pending.
1. Objective
Evaluate whether a zero-cost local vision-language model can assist AllergyGuard with packaged-food identification, ingredient transcription and allergen declaration extraction on the development laptop.
2. Environment and deployment
Item	Observed configuration
CPU	Intel Core i5-1235U, 10 cores, 12 logical processors reported by Docker
RAM	15.68 GB
GPU	Intel Iris Xe integrated graphics
Docker memory	7.596 GiB
Free storage	Approximately 199 GiB
Runtime	llama.cpp Docker server
Image	ghcr.io/ggml-org/llama.cpp:server
Pulled image digest	sha256:9abaead7ab047ce5b15d20277e42436f0b6298323c2cd1bedf8732c7dda8226c
Model	ggml-org/SmolVLM2-500M-Video-Instruct-GGUF:Q8_0
Model snapshot	ccd7aae53bcb1997355c2f094959e72b3642ce17
Vision projector	mmproj-SmolVLM2-500M-Video-Instruct-Q8_0.gguf
Runtime settings	6 threads, 4 slots, 8192 context tokens per slot
Endpoint	http://localhost:8081
Idle container RAM	693.5 MiB (8.92% of Docker memory)
Idle CPU snapshot	0.02%
Initial startup	Approximately 91 seconds, including initial retrieval
Disk writes / network received	546 MB / 622 MB (container counters, not exact model file sizes)
API charges	₹0; electricity and internet usage not measured


Deployment defects and resolution
1. Original image ghcr.io/ggerganov/llama.cpp:server could not be resolved. Replaced with ghcr.io/ggml-org/llama.cpp:server and successfully pulled.
2. Original model reference HuggingFaceTB/SmolVLM2-2.2B-Instruct-GGUF returned HTTP 401 and model loading failed. The precise cause of the 401 was not independently established. Switched to the public 500M GGUF model above.
3. During retrieval, /health returned HTTP 503 with Loading model. Subsequently /v1/models returned the model and logs confirmed successful multimodal initialization.
Runtime confirmation:
loaded multimodal model
server_run_i: model loaded
server_on_li: listening on http://0.0.0.0:8081
The server warned that no API key was set and CORS allowed all origins. Keep host access loopback-only or use a private container network; actual port binding and authentication configuration require verification. The orphan test database warning was unrelated; do not remove unrelated containers during testing.
3. Experimental method
Four packaged-food images were submitted individually to /v1/chat/completions using PowerShell, base64 image data, temperature 0 and max_tokens 350. The prompt was:
Identify the product and transcribe the visible ingredients and allergen declarations exactly. Do not invent missing text.

One request per image was timed using a client-side stopwatch. Timings include request/response overhead, not just model computation. No controlled crop, repeated trials or baseline comparison was performed. Image provenance is not established as real-world photography; the strawberry image selection is assumed from the test instructions, not independently confirmed.
Scoring convention
Count unique correctly named reference ingredients; accept British/American spelling variants and ignore invented quantities for name matching only. Exclude incomplete names and misspellings. Score complete explicit allergen declarations separately. Hallucinations remain errors even when the ingredient name receives credit. These are manual exploratory recall scores, not overall accuracy or clinical safety metrics.
4. Raw outputs and reference comparisons
4.1 Strawberry milk drink
Reference (from earlier label transcription): Milk, Water, Sugar, Strawberry Pulp, Stabilizer, Natural Flavour. Contains: Milk.

Raw output:
 A milk bottle with a strawberry label.
Inference time: 9.2297154 seconds
General visual recognition only; no ingredient transcription or explicit declaration. Score: 0/6, declaration incomplete.
4.2 Tadka Crunch Spicy Masala Mixture
Image: 02_spicy_masala_mixture.webp

Reference: Gram Flour, Peanuts, Rice Flakes, Edible Vegetable Oil, Red Chilli Powder, Salt, Curry Leaves, Turmeric, Sugar. Contains: Peanuts.

Raw output:
 The image shows a bag of Tada Crunch Spicy Masala Mix, which is a product of Authentic Indian Snack. The bag is predominantly red with a yellow label and features the Tada Crunch logo. The ingredients listed on the label include Gram Flakes, Peanuts, Rice, Red Chilli Powder, Salt, Curry Leaves, Turmeric, Sugar, and Peanuts. The bag also contains a list of other ingredients, such as Vegetable Oil, Edible Vegetable Oil, Red Chilli Powder, Salt, Curry Leaves, Turmeric, Sugar, and Peanuts. The label also mentions that the product is "Authentic Indian Snack."
Inference time: 11.1612205 seconds
Reference	Result
Gram Flour	Incorrect: Gram Flakes
Peanuts	Correct
Rice Flakes	Partial: Rice
Edible Vegetable Oil	Correct
Red Chilli Powder	Correct
Salt	Correct
Curry Leaves	Correct
Turmeric	Correct
Sugar	Correct
Contains: Peanuts	Not separately extracted


Score: 7/9. Product name misspelled; ingredients duplicated.
4.3 Roasted Sesame Crackers
Image: 06_roasted_sesame_crackers.webp

Reference: Rice Flour, Sesame Seeds, Wheat Flour, Vegetable Oil, Salt, Sugar, Spices. Contains: Sesame, Wheat.

Raw output:
 A hand holding a bag of roasted sesame crackers. The bag is labeled "Roasted Sesame Crackers" and contains 650g of sesame seeds, 650g of sesame oil, 650g of salt, and 650g of wheat.
Inference time: 13.0086734 seconds
Reference	Result
Rice Flour	Missing
Sesame Seeds	Name correct; quantity invented
Wheat Flour	Partial: wheat; quantity invented
Vegetable Oil	Incorrect: sesame oil; quantity invented
Salt	Name correct; quantity invented
Sugar	Missing
Spices	Missing
Contains: Sesame, Wheat	Not separately extracted


Score: 2/7. Four unsupported quantities and an unsupported oil identity. Allergen mentions are not equivalent to transcription of the explicit declaration.
4.4 SwadKitchen Creamy Instant Soup Mix
Image: 05_creamy_instant_soup_mix.webp

Reference: Corn Starch, Maltodextrin, Whey Powder, Milk Solids, Yeast Extract, Onion Powder, Garlic Powder, Salt, Flavour Enhancer. Contains: Milk.

Raw output:
 A packet of SwadKitchen's creamy instant soup mix sits on a speckled granite countertop. The packet is labeled "Creamy Instant Soup Mix" and lists the ingredients as "Corn Starch, Maltodextin, Onion Powder, Garlic Powder, Salt, Flavor Enhancer, Milk." The packet also contains "Contains: Milk."
Inference time: 14.3417201 seconds
Reference	Result
Corn Starch	Correct
Maltodextrin	Misspelled: Maltodextin
Whey Powder	Missing
Milk Solids	Partial: Milk
Yeast Extract	Missing
Onion Powder	Correct
Garlic Powder	Correct
Salt	Correct
Flavour Enhancer	Correct spelling variant
Contains: Milk	Correct


Score: 5/9. Missing whey powder is a safety-relevant omission, although milk was explicitly identified in this case.
5. Aggregate results
Image	Correct / reference	Ingredient recall	Complete declaration	Latency (s)
Strawberry milk	0/6	0.0%	No	9.23
Masala mixture	7/9	77.8%	No	11.16
Sesame crackers	2/7	28.6%	No	13.01
Instant soup	5/9	55.6%	Yes	14.34
Total / mean	14/31	45.2%	1/4 (25%)	11.94


Arithmetic correction: the earlier conversational summary reported 13/31 (41.9%). The individual scores actually sum to 14/31 (45.2%). This report uses the corrected total. This recall is not exact transcription accuracy because the scoring permits spelling variants and ignores unsupported quantities for name matching.
6. Findings and recommended architecture
- Local deployment and actual image inference succeeded without paid API calls.
- General visual recognition is promising but exact product identification remains inconsistent.
- Ingredient transcription is unreliable; omissions, substitutions, duplication and unsupported quantities were observed.
- Keep the 500M model disabled by default for ingredient extraction and allergen assessment. Retain it as an optional research baseline or candidate for limited visual recognition, subject to further testing.
- Tesseract OCR, normalization, knowledge graph and deterministic evidence-based decisions remain primary. AI output must not independently authorize allergen absence or override verified evidence.
- OpenRouter free vision may be an optional assistance provider, subject to verified capability, quota, privacy and availability. Neither local nor remote AI should be invoked when deterministic evidence is sufficient.
- Cloud deployment must operate independently of the laptop. Local model weights are optional and should not be committed to GitHub or required in the production image. When AI is unavailable, continue deterministic processing and preserve uncertainty.
7. Next experiments (proposed, not completed)
1. Verify a compatible public SmolVLM2-2.2B GGUF repository and benchmark a quantized variant such as Q4_K_M if feasible. Retain the 500M baseline; run one model at a time initially.
2. Repeat the same images and prompt; separately test cropped labels and measure peak RAM, latency and failures.
3. Compare Tesseract, local models and eligible free OpenRouter vision using identical references. Measure ingredient precision/recall, CER/WER, declaration extraction, hallucinations and safety-relevant omissions.
4. Verify actual AllergyGuard backend invocation, task-aware provider selection, fallback, cache persistence, private networking and independent cloud startup.
5. Expand to a provenance-verified real-world image dataset and repeated trials before making general performance claims.
8. Limitations and verification status
This report is based on user-supplied terminal outputs and visible label images, not an independently executed experiment. Four images and one inference each are insufficient for statistical or clinical validation. No measured Tesseract comparison, OpenRouter comparison, peak inference memory, concurrent workload test, restart persistence test or end-to-end AllergyGuard integration test is available here. The larger model is a proposed candidate, not a verified deployment. The reported timings and resource usage apply only to the observed laptop configuration.