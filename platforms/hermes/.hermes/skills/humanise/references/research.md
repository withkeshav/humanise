# Background: how the checks work and why this skill exists

Background only. Humanise is a writing and language voice skill, not a tool for disguising AI-written text, and its voice is writing voice, not audio. Do not lecture the user with it mid-task. Use it to answer questions about what the skill does and does not promise.

Sources are listed at the end. Turnitin guides and provider watermark and provenance documents were checked on 20 December 2026. Points carried over from the original brief without independent verification are marked *(from the brief)*.

---

## The bottom line

The safe position is not "undetectable text". It is text that is genuinely the writer's own in argument and voice, with a draft history that shows how it was built and an honest record of how AI helped. That combination holds up in front of a detector, an examiner, or an appeal.

A detector score is evidence of nothing on its own. Turnitin itself says its percentage "should not be used as the sole basis for action". Watermarks and content credentials can add useful provenance signals, but they do not prove authorship or accuracy either. Even so, clean writing that sounds machine-like is common, and readers notice it. That is the problem this skill solves. It is a quality problem, not a detector problem.

---

## Two separate checks, not one

| | Similarity check | AI writing detection |
|---|---|---|
| Asks | Does this text match something that already exists? | Does this text look statistically like LLM output (or LLM output rewritten by a paraphraser or humaniser tool)? |
| Method | Compares text with web pages, journals, and past papers | A trained classifier scores sentences in context |
| What helps | Correct quoting and citing, and genuine rewriting of ideas | Real authorship, a visible writing process, and natural voice |
| What is claimed to defeat it | Little beyond original wording; close paraphrase is still matched | No reliable trick; Turnitin says it detects text modified by paraphrasers and bypassers |

---

## How Turnitin's AI writing detection works (checked December 2026)

From Turnitin's own guides:

- **What it is:** a transformer-based classifier. Turnitin says the model "is not explicitly programmed to evaluate specific signals such as 'burstiness', 'perplexity', or other individual metrics". It learns statistical patterns from training data on known human and AI writing, and many learned patterns work together. The intuition about predictability and rhythm is still useful for writers, but do not tell users the detector runs a formula on those two numbers.
- **Scoring:** the model gives each sentence a score between 0 and 1 in the context of surrounding text. Sentences above a threshold are labelled AI. The document score is the percentage of scored sentences above the threshold, not the share of words.
- **What is skipped:** the model removes strings it predicts are not prose sentences, such as lists, headers, references, data tables, and text that looks like formulas or code. Depending on language, submissions with fewer than 300 words of evaluated text are not processed at all.
- **Score bands:** scores from 1% to 19% are shown only as an asterisk, with no percentage and no highlights. Scores below 20% are not displayed. A dash means the paper was not processed.
- **Limits:** 300 to 30,000 words of qualifying text, file under 100 MB, accepted formats include .docx, .pdf, .txt, and .rtf.
- **Languages:** AI writing detection covers long-form English, Spanish, Japanese, Modern Arabic, Dutch, German, Turkish, French, and Greek. AI paraphrasing and bypasser detection is English only.
- **Models:** the FAQ lists models across the Claude, GPT, Gemini, Llama, DeepSeek, Grok, Mistral, and Amazon families. The list changes; the brief's "about 35" was accurate at the time of writing, and the FAQ listed 33 on 20 December 2026.
- **Bypasser detection:** since 27 August 2025, the English model also flags text that may have been modified by an AI paraphraser or bypasser ("humaniser") tool. It is folded into the overall "AI-generated" category in the report.
- **October 2026 update:** Turnitin says it updated its English model architecture to improve accuracy at transition points where text changes between human and likely AI writing. In plain words, text that mixes human and AI paragraphs is what it watches most closely.
- **Vendor position:** Turnitin says it does not make a determination of misconduct and that the indicator should not be the sole basis for action. It states a target false positive rate under 1% for documents with over 20% AI writing, says it tests updates on more than 700,000 papers written before ChatGPT, and notes that keeping false positives low can mean missing some AI text. Those figures are vendor-reported, not independent.

## AI detection and provenance systems at a glance (checked December 2026)

Several different tools sit under the label "AI detection". They answer different questions:

| System | What it looks at | What it can show | Main limits |
|---|---|---|---|
| **Turnitin AI writing detection** | A trained classifier scores prose sentences in context; the document score is the share of evaluated sentences above its threshold | Likely AI-generated or AI-paraphrased prose in supported languages; Turnitin says it is not a misconduct finding and should not be the sole basis for action | Needs at least 300 words of qualifying prose; skips lists, references, tables, and code; hides scores below 20%; vendor tests report a false-positive target below 1%; independent research reports weaker accuracy on hybrid, long, and scientific text, and other work documents false-positive risk for non-native English writers |
| **Google DeepMind SynthID-Text** | A generative watermark that nudges low-stakes token choices using a keyed function of recent tokens | Whether text was likely produced by a watermarked model such as Gemini, when checked with the provider's key | Needs enough text and a key; weaker on short, factual, code-heavy, or heavily edited text; a complete rewrite can remove it; it does not prove who wrote the text |
| **Anthropic Claude text watermark** | A version of SynthID-Text applied to words Claude chooses; global at launch; no hidden characters | Likelihood that Claude was involved at some point; separate C2PA Content Credentials for supported files | Weak on proofreading, short text, factual passages, code, and heavy edits; cannot distinguish "Claude wrote this" from "Claude heavily edited this"; detection API is in private preview |
| **OpenAI textGrain** | An entropy-calibrated generative watermark; eligible ChatGPT and Codex output in the EU is marked by default, and API customers can opt in globally | Likelihood that eligible OpenAI output carries a watermark, checked with OpenAI's key | Regional and plan differences; API watermarking is off by default; detector access is limited to approved researchers and expert organizations |
| **xAI Grok text watermark** | SynthID-Text in the Grok API; text watermarking is off by default and team admins enable it per model; audio is watermarked by default | Whether eligible Grok output was watermarked, with a key and approved detector access | Text watermarking is not universal; detection is application-only; longer text gives a stronger signal |
| **C2PA Content Credentials** | A cryptographically signed provenance record in a supported file's metadata | Which tools touched a file, when, and what changes were recorded, if the credential is present and intact | Not an invisible text watermark; metadata can be stripped; says only that a tool was involved, not that the text is accurate or wholly machine-written |

### What provider watermarks add

- **SynthID-Text.** Google DeepMind's SynthID-Text is a generative watermark that modifies token sampling with a keyed hash of recent tokens (the Nature paper uses a four-token context) and detects the signal without access to the model. A live experiment covered nearly 20 million Gemini responses, and the paper reports no loss of quality. The paper also says no text detection method is foolproof. (Dathathri et al., 2024)
- **Gemini deployment.** An SRI Lab probe of Gemini APIs in October 2026 reported that all tested Gemini models were watermarked, used a four-token context, and also watermarked hidden thinking traces. It is a point-in-time, non-peer-reviewed probe, not a guarantee about every model or surface. (Gloaguen et al., 2026)
- **Claude.** Anthropic's watermark, announced on 14 August 2026 and updated on 1 September 2026, is a version of SynthID-Text. Anthropic says it carries no user information, applies globally at launch, and cannot prove authorship. It answers only "how likely is it that Claude was involved?" and weakens or disappears on short text, factual passages, code, light proofreading, and complete rewrites. Translations made by Claude carry it because Claude chooses every word. The detection API is in private preview, and supported files such as images can carry C2PA Content Credentials instead. (Anthropic, 2026)
- **OpenAI textGrain.** textGrain was announced on 5 October 2026, with an expanded technical report and code released on 8 December 2026. Eligible ChatGPT and Codex text in the EU is watermarked by default. API customers worldwide can opt in for select models, but watermarking stays off by default in the API. Detector access is limited to approved researchers and expert organizations. OpenAI reports that detection falls with shorter or more constrained text and with editing: in its examples, replacing 10% of words with synonyms cut detection from about 92% to 66%, and replacing 25% cut it to 17%. OpenAI also states that a watermark does not measure human contribution, establish ownership, verify accuracy, or prove human authorship when absent. (OpenAI, 2026; Li et al., 2026)
- **Grok.** The Grok API documentation says text watermarking is off by default and can be enabled per model by team admins. It uses SynthID-Text, adds no characters or hidden text, and detection is statistical: watermarked, not watermarked, or uncertain. Access to the detection API is by application. Audio from the voice APIs is watermarked by default, with regional exceptions. (Grok API documentation, checked 20 December 2026)
- **C2PA and the EU AI Act.** C2PA Content Credentials are signed metadata assertions about a file's origin, edits, and AI use. They are not an invisible text watermark; a credential can be removed or lost, and an intact one says only that a tool was involved. The EU AI Act Article 50 requires providers of generative AI systems to mark AI-generated or manipulated audio, image, video, and text in a machine-readable format and make it detectable as artificially generated or manipulated. The EU Code of Practice on Transparency of AI-Generated Content was signed in July 2026. That rule is why the major providers are deploying text marking now. (C2PA, 2026; European Commission, 2026; Anthropic, 2026)

### What this means for this skill

- A detector score guesses from style; a watermark tests a keyed signal left during generation; a content credential records which tools handled a file. None of them proves who wrote a text, whether it is accurate, or whether a person wrote every word.
- A watermark can show that a provider was involved at some point. It cannot separate "the model wrote this" from "the model heavily edited this". Editing, translation, short text, factual text, and code all weaken the signal. A complete rewrite can remove it.
- A missing watermark does not prove human authorship. Many services leave text unmarked by default, have no public detector, or use a different key.
- Never strip, hide, or alter watermarks, content credentials, metadata, or AI-use records. Do not help disguise AI involvement. Keep the AI-use log and follow the institution's, publisher's, or client's disclosure rules.

## Predictability and rhythm: useful for writers, not a secret formula

Detectors are trained on the fact that language models tend to pick the most probable next word, while people are inconsistent and idiosyncratic. Two ideas explain the intuition:

1. **Perplexity (predictability):** how surprised a language model would be by each next word. AI text tends to be very predictable. Human writers make odd, specific, personal word choices.
2. **Burstiness (rhythm):** how much sentence length and predictability swing across a text. AI keeps an even beat. People write a long winding sentence, then a short one, then maybe a fragment.

Modern detectors use trained classifiers that learn many patterns at once. That is why simple tricks (swapping synonyms, adding typos, sprinkling slang) stopped working and often make writing worse. This skill uses the underlying ideas for what they are good for: making prose clearer, more specific, and more like its author.

## What long documents give away

Over 50 to 100 pages, the gap between human and machine tends to grow. A human writer changes across a long manuscript. A model does not.

| Signal | AI over a long document | Human over a long document |
|---|---|---|
| Vocabulary | Narrow; the same safe words return | Widens and narrows with topic and the writer's energy |
| Ideas | Circles back to the same points in new words | Builds on them, drops threads, picks some up chapters later |
| Tone and stance | Flat and even from page 1 to page 100 | Drifts: sharper in one chapter, tired in another |
| Closure | Every paragraph and section is neatly wrapped | Some sections end abruptly or open a question |
| Structure | Every section is built the same way | Each section is shaped by what it needs |

The fix is not to fake this drift. It is to write different sections on different days, from different notes, with real stakes in some parts and less in others. The unevenness then comes on its own. This skill can name where a draft feels too uniform, but the writer has to supply the section-specific detail.

---

## Where detectors are weak, and where they are not

**Weak:** Plain, clean, formal writing looks machine-like to these tools. A Stanford study (Liang et al., 2023) found that seven GPT detectors flagged an average of 61.22% of TOEFL essays written by non-native English speakers as AI-generated, while getting U.S.-born eighth-grade essays almost perfectly right. The authors warn that non-native English writers are at real risk of false accusation. Plain academic English, including Indian English academic prose, is at real risk of false flags.

A separate 2026 study (Hadra et al.) compared Turnitin and Originality on 192 texts: authentic EFL student writing produced before generative AI was widespread, professional human-authored text, AI-generated text, and hybrid text. Turnitin's overall accuracy was 0.61 and macro-average recall 0.51, against 0.69 and 0.60 for Originality. Both struggled most with hybrid text, and accuracy fell with longer texts and scientific genres. The authors concluded that detectors should only prompt further inquiry, not decide misconduct. This is one study with limits, not a universal accuracy figure, but it shows why a Turnitin percentage cannot settle an authorship question.

**Stronger:** On raw or lightly edited AI text at document level, detectors are well above chance. And Turnitin is moving beyond the text itself.

**The bigger shift: process, not text.** Turnitin Clarity records a Writing Report with writing time, writing sessions, pasted-text findings, AI chat activity, and a timeline playback of additions, deletions, and pastes. Where an institution uses it, the question shifts from "does this read like AI" to "how was this written over time". That is why this skill logs what the AI did and leaves the argument, the sources, and the final judgment with the writer.

## Figures to treat with care

Numbers circulate in online prompts, such as "60% accuracy on hybrid and 50% on humanised text", "under 4% still flagged after humanising", and "perplexity 21.6 vs 87.3 in thesis introductions". The brief's author could not trace these to a source. Do not repeat them. Likewise, any claim that a particular rewrite will lower a detector score is a promise no one can keep.

---

## How similarity checks treat quotes and citations

From Turnitin's exclusion guides; the instructor or institution chooses which filters are on.

- Quoted text is excluded only when marked with supported quotation marks. Straight double quotation marks are the safe default. Older Turnitin exclusion definitions list straight single quotation marks as unsupported; a newer filter guide lists them as supported. Use double quotation marks.
- Indented block quotes are excluded when the file is .doc or .docx.
- Text after a heading such as References, Bibliography, or Works Cited is excluded when the bibliography filter is on. Use a literal, standard heading such as "References".
- Matches shorter than the small-match threshold (default 8 words, 8 is the minimum) can be hidden.
- In-line citations can be recognised by the "exclude cited text" filter, but a cited sentence can still match if its wording was copied. A citation does not protect copied wording. Quotation marks do. An idea needs a citation even when fully reworded.

---

## Sources

Checked 20 December 2026:

- Turnitin, *Turnitin's AI writing detection capabilities FAQs* (updated 14 December 2026). https://guides.turnitin.com/hc/en-us/articles/28477544839821-Turnitin-s-AI-writing-detection-capabilities
- Turnitin, *AI writing detection model* (release notes, including August 2025 and October 2026). https://guides.turnitin.com/hc/en-us/articles/28294949544717-AI-writing-detection-model
- Turnitin, *Using the AI Writing Report*. https://guides.turnitin.com/hc/en-us/articles/22774058814093-Using-the-AI-Writing-Report
- Turnitin, *Reviewing your Clarity submission and Writing Report*. https://guides.turnitin.com/hc/en-us/articles/36983190006413-Reviewing-your-Clarity-submission-and-Writing-Report
- Turnitin, *How exclusion filters refine the Similarity Report*. https://guides.turnitin.com/hc/en-us/articles/23539146689549-How-exclusion-filters-refine-the-Similarity-Report
- Turnitin, *Bibliography and quote exclusion definitions*. https://help.turnitin.com/sv/integrity/studenter/lti/likhetsrapporten/bibliography-and-quote-exclusion-definitions.htm
- Hadra, M., Cambridge, K., & Mesbah, M. (2026). Evaluating the accuracy and reliability of AI content detectors in academic contexts. *International Journal for Educational Integrity*, 22, 4. https://doi.org/10.1007/s40979-026-00213-1
- Liang, W., et al. (2023). GPT detectors are biased against non-native English writers. *Patterns*, 4(7), 100779. https://doi.org/10.1016/j.patter.2023.100779. Summary: Stanford HAI, *AI-Detectors Biased Against Non-Native English Writers*. https://hai.stanford.edu/news/ai-detectors-biased-against-non-native-english-writers
- Dathathri, S., See, A., Ghaisas, S., et al. (2024). Scalable watermarking for identifying large language model outputs. *Nature*, 634, 818-823. https://doi.org/10.1038/s41586-024-08025-4
- Gloaguen, T., Staab, R., Minchev, K., & Vechev, M. (2026, October 21). Probing the SynthID-text deployment on Gemini APIs. ETH Zurich SRI Lab. https://www.sri.inf.ethz.ch/blog/probing-synthid-gemini-apis
- Anthropic (2026, August 14; updated September 1, 2026). *How Claude's text watermark works*. https://www.anthropic.com/news/claude-text-watermark
- OpenAI (2026, October 5; updated December 2 and December 8, 2026). *Our approach to EU text provenance rules*. https://openai.com/index/eu-text-provenance/
- Li, X., Wen, G., Chen, X., Long, Q., Jain, A., Joly, F., Lam, M., Song, Q., & Su, W. (2026, December). *textGrain: Entropy-calibrated watermarking for language model text*. OpenAI. https://cdn.openai.com/pdf/5355b4b4-9738-4fb1-9027-5c1cbbc4200c/textgrain-entropy-calibrated-watermarking-for-language-model-text-dec-2026.pdf
- Grok API documentation. *Output watermarking*. https://docs.grok.com/developers/advanced-api-usage/watermarking
- C2PA (2026). *C2PA and Content Credentials Explainer* (specification 2.4). https://spec.c2pa.org/specifications/specifications/2.4/explainer/Explainer.html
- European Commission (updated 24 July 2026). *Transparency obligations under Article 50 of the AI Act*. https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act
- European Data Protection Supervisor. *Digital content provenance and authenticity* (TechSonar). https://www.edps.europa.eu/our-work/our-role-technology-monitoring/techsonar/digital-content-provenance-and-authenticity_en
- Wikipedia, *Signs of AI writing* (WikiProject AI Cleanup), for the pattern catalogue. https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing

Cited in the original brief, not independently re-verified here:

- Turnitin, AI writing detection model architecture white paper (2024).
- Plagiarism Today, Turnitin launches anti-AI humaniser feature (August 2025).
- Counter Turing Test CT2: AI-generated text detection is not as easy as you may think.
- Times Higher Education, Inconsistent AI detection should prompt assessment rethink (June 2026).
- Four-detector comparison on hybrid and humanised texts, International Journal for Educational Integrity, 2026.
- Detection of AI-edited human writing, Education and Information Technologies, 2026.
