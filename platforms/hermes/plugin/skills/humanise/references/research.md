# Background: how the checks work and why this skill exists

Background only. Humanise is a writing and language voice skill, not a tool for disguising AI-written text, and its voice is writing voice, not audio. Do not lecture the user with it mid-task. Use it to answer questions about what the skill does and does not promise.

Sources are listed at the end. Turnitin, COPE, ICMJE, and publisher policy pages were checked on 21 December 2026; the provider watermark and provenance documents were checked on 20 December 2026. Statements are labelled as vendor claims, peer-reviewed findings, or inference. Nothing here is a target to tune for. Never use these findings to choose wording, quoting, formatting, structure, or citations to lower a detector or similarity score, hide a match, or strip a watermark. Do not quote this file as evasion guidance; use it only for background, disclosure, and accurate citation formatting.

---

## The bottom line

The safe position is not "undetectable text". It is text that is genuinely the writer's own in argument and voice, with a draft history that shows how it was built and an honest record of how AI helped. That combination gives an examiner, editor, or appeal panel something checkable.

A detector score is evidence of nothing on its own. Turnitin itself says its percentage "should not be used as the sole basis for action". Watermarks and content credentials can add useful provenance signals, but they do not prove authorship or accuracy either. Even so, clean writing that sounds machine-like is common, and readers notice it. That is the problem this skill solves. It is a quality problem, not a detector problem.

---

## Two separate checks, not one

| | Similarity check | AI writing detection |
|---|---|---|
| Asks | Does this text match something that already exists? | Does this text look statistically like LLM output (or LLM output rewritten by a paraphraser or humaniser tool)? |
| Method | Compares text with web pages, journals, and past papers | A trained classifier scores sentences in context |
| What helps | Correct quoting and citing, and genuine rewriting of ideas | Real authorship, a visible writing process, and natural voice |
| What is claimed to defeat it | Little beyond original wording; close paraphrase is still matched | No verified evasion method is presented here. Turnitin claims English-only paraphrase and bypasser detection; independent evaluations of paraphrased or "humanised" text report mixed and limited results |

---

## How Turnitin's AI writing detection works (checked 21 December 2026)

From Turnitin's own guides, release notes, and a 2023 blog post:

- **What it is:** a transformer-based classifier. Turnitin says the model "is not explicitly programmed to evaluate specific signals such as 'burstiness', 'perplexity', or other individual metrics". It learns statistical patterns from training data on known human and AI writing, and many learned patterns work together. The intuition about predictability and rhythm is still useful for writers, but do not tell users the detector runs a formula on those two numbers.
- **Scoring:** the model gives each sentence a score between 0 and 1 in the context of surrounding text. Sentences above a threshold are labelled AI. The document score is the percentage of evaluated sentences above the threshold, not the share of words, and is not necessarily the percentage of the whole submission.
- **What is skipped:** the model removes strings it predicts are not prose sentences, such as lists, headers, references, data tables, and text that looks like formulas or code. Depending on language, submissions with fewer than 300 words of evaluated text are not processed at all.
- **Score bands:** scores from 1% to 19% are shown only as an asterisk, with no percentage and no highlights. Scores below 20% are not displayed as a number. A dash means the paper was not processed. Turnitin's pages are not fully consistent about 0% and "0 to 20", so report the state printed in the report.
- **Limits:** 300 to 30,000 words of qualifying text, file under 100 MB, accepted formats include .docx, .pdf, .txt, and .rtf. Turnitin says no "right" or "target" score exists, that the indicator "should not be used as the sole basis for action", and that short documents tend to be "all or nothing".
- **Languages:** the FAQ lists long-form English, Spanish, Japanese, Modern Arabic, Dutch, German, Turkish, French, and Greek. The AI Writing Report guide lists seven languages and omits French and Greek; vendor pages disagree. AI paraphrasing and bypasser detection is English only. Unsupported languages are not processed.
- **Models:** the FAQ lists models across the Claude, GPT, Gemini, Llama, Grok, Mistral, and Amazon families. The list changes; the FAQ table listed 33 models on 21 December 2026.
- **Paraphrase and bypasser detection:** Turnitin announced detection of AI word-spinner text on 6 December 2023, split out an "AI-generated text that was AI-paraphrased" category in July 2024 (naming QuillBot as an example), and on 27 August 2025 added AI bypasser tools to the "'AI-generated only' category". The current FAQ says text modified by an AI paraphraser or bypasser ("humaniser") tool is folded into the overall indicator, is English only, and the tool names are not disclosed.
- **October 2026 update:** the FAQ says the English model architecture was updated "to improve accuracy at transition points where text changes between human and likely AI-generated content". The 14 October 2026 release note only says detection was improved while minimising false positives, and that existing reports are not updated retroactively.
- **Vendor accuracy claims:** Turnitin says it seeks a false positive rate under 1% "for documents with over 20% of AI writing", tests updates on more than 700,000 papers written before ChatGPT, and accepts that it may miss some AI text to keep false positives low. Its 2023 blog states the sentence-level false positive rate is around 4% and that 54% of those sentences sit next to actual AI writing. The FAQ says false positives can include text without much structural variation, text that repeats itself, and text paraphrased without new ideas. These are vendor-reported figures, not independent results.
- **Misconduct and interpretation:** Turnitin says it does not determine misconduct and that the percentage is not a definitive grading measure. Its blog says the report should "initiate a conversation, not to draw a conclusion".
- **Repository and privacy:** there is no separate repository for AI writing detection. Institutions choose whether papers enter the similarity repository; AI results are retained as part of the similarity report. Institutions can disable detection; customers can request full deletion of submissions, but not partial deletion of only the AI component.
- **Second-language writers:** Turnitin says its training data included second-language learners; its 2023 blog tested L1 and L2 texts and reported small differences at 300+ words after modifying the detector to score short texts, and larger differences for shorter texts. Independent evidence disagrees across datasets (see below).

## AI detection and provenance systems at a glance (checked 21 December 2026 for detector and policy sources; 20 December 2026 for watermarks)

Several different tools sit under the label "AI detection". They answer different questions:

| System | What it looks at | What it can show | Main limits |
|---|---|---|---|
| **Turnitin AI writing detection** | A trained classifier scores prose sentences in context; the document score is the share of evaluated sentences above its threshold | Likely AI-generated or AI-paraphrased prose in supported languages; Turnitin says it is not a misconduct finding and should not be the sole basis for action; vendor target is under 1% false positives for documents with over 20% AI writing | Needs at least 300 words of qualifying prose; skips lists, references, tables, and code; hides scores below 20%; paraphrasing and bypasser detection is English only; vendor-reported sentence-level false-positive rate is around 4%; independent studies report weak performance on hybrid, longer, scientific, and "humanised" text, and mixed evidence on second-language writers |
| **Google DeepMind SynthID-Text** | A generative watermark that nudges low-stakes token choices using a keyed function of recent tokens | Whether text was likely produced by a watermarked model such as Gemini, when checked with the provider's key | Needs enough text and a key; weaker on short, factual, code-heavy, or heavily edited text; a complete rewrite can remove it; it does not prove who wrote the text |
| **Anthropic Claude text watermark** | A version of SynthID-Text applied to words Claude chooses; global at launch; no hidden characters | Likelihood that Claude was involved at some point; separate C2PA Content Credentials for supported files | Weak on proofreading, short text, factual passages, code, and heavy edits; cannot distinguish "Claude wrote this" from "Claude heavily edited this"; detection API is in private preview |
| **OpenAI textGrain** | An entropy-calibrated generative watermark; eligible ChatGPT and Codex output in the EU is marked by default, and API customers can opt in globally | Likelihood that eligible OpenAI output carries a watermark, checked with OpenAI's key | Regional and plan differences; API watermarking is off by default; detector access is limited to approved researchers and expert organisations |
| **xAI Grok text watermark** | SynthID-Text in the Grok API; text watermarking is off by default and team admins enable it per model; audio is watermarked by default | Whether eligible Grok output was watermarked, with a key and approved detector access | Text watermarking is not universal; detection is application-only; longer text gives a stronger signal |
| **C2PA Content Credentials** | A cryptographically signed provenance record in a supported file's metadata | Which tools touched a file, when, and what changes were recorded, if the credential is present and intact | Not an invisible text watermark; metadata can be stripped; says only that a tool was involved, not that the text is accurate or wholly machine-written |

### What provider watermarks add

- **SynthID-Text.** Google DeepMind's SynthID-Text is a generative watermark that modifies token sampling with a keyed hash of recent tokens (the Nature paper uses a four-token context) and detects the signal without access to the model. A live experiment covered nearly 20 million Gemini responses, and the paper reports no loss of quality. The paper also says no text detection method is foolproof. (Dathathri et al., 2024)
- **Gemini deployment.** An SRI Lab probe of Gemini APIs in October 2026 reported that all tested Gemini models were watermarked, used a four-token context, and also watermarked hidden thinking traces. It is a point-in-time, non-peer-reviewed probe, not a guarantee about every model or surface. (Gloaguen et al., 2026)
- **Claude.** Anthropic's watermark, announced on 14 August 2026 and updated on 1 September 2026, is a version of SynthID-Text. Anthropic says it carries no user information, applies globally at launch, and cannot prove authorship. It answers only "how likely is it that Claude was involved?" and weakens or disappears on short text, factual passages, code, light proofreading, and complete rewrites. Translations made by Claude carry it because Claude chooses every word. The detection API is in private preview, and supported files such as images can carry C2PA Content Credentials instead. (Anthropic, 2026)
- **OpenAI textGrain.** textGrain was announced on 5 October 2026, with an expanded technical report and code released on 8 December 2026. Eligible ChatGPT and Codex text in the EU is watermarked by default. API customers worldwide can opt in for select models, but watermarking stays off by default in the API. Detector access is limited to approved researchers and expert organisations. OpenAI reports that detection falls with shorter or more constrained text and with editing: in its examples, replacing 10% of words with synonyms cut detection from about 92% to 66%, and replacing 25% cut it to 17%. OpenAI also states that a watermark does not measure human contribution, establish ownership, verify accuracy, or prove human authorship when absent. (OpenAI, 2026; Li et al., 2026)
- **Grok.** The Grok API documentation says text watermarking is off by default and can be enabled per model by team admins. It uses SynthID-Text, adds no characters or hidden text, and detection is statistical: watermarked, not watermarked, or uncertain. Access to the detection API is by application. Audio from the voice APIs is watermarked by default, with regional exceptions. (Grok API documentation, checked 20 December 2026)
- **C2PA and the EU AI Act.** C2PA Content Credentials are signed metadata assertions about a file's origin, edits, and AI use. They are not an invisible text watermark; a credential can be removed or lost, and an intact one says only that a tool was involved. Article 50(2) of the EU AI Act requires providers of AI systems generating synthetic audio, image, video, or text content to mark outputs in a machine-readable format and make them detectable as artificially generated or manipulated, subject to exceptions for assistive standard editing, non-substantial alteration, and law enforcement (Article 50(2); Commission Guidelines C/2026/6005, paragraphs 90 to 92). Article 50(4), second subparagraph, requires deployers to disclose AI-generated or manipulated text published to inform the public on matters of public interest, unless the text has undergone human review or editorial control and a natural or legal person holds editorial responsibility for publication (Article 50(4); Guidelines paragraphs 130 to 138). Article 50 applies from 2 August 2026. The voluntary Code of Practice on Transparency of AI-Generated Content was published on 10 June 2026 and assessed as adequate by the Commission and the AI Board in July 2026. (C2PA, 2026; European Commission, 2026; Regulation (EU) 2024/1689, Article 50)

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

**A clear false-positive result, with limits.** Liang et al. (2023, *Patterns*) tested seven off-the-shelf detectors on 91 TOEFL essays written by non-native English speakers and 88 US eighth-grade essays. The published paper reports that the seven flagged an average of 61.3% of the TOEFL essays as AI-generated (61.22% in the arXiv version), with 18 of 91 flagged by all seven and 89 of 91 by at least one, while the US essays were close to perfectly classified. The seven were Originality.AI, Quill.org, Sapling, OpenAI's detector, Crossplag, GPTZero, and ZeroGPT. **Turnitin was not among them.** The sample is small, the essays are short, and the detectors are an earlier generation. It supports caution about short non-native English essays, not a universal claim about every detector or every Indian English text. The inference that plain academic English, including Indian English academic prose, faces false-flag risk is this skill's reading of the combined evidence, not a finding of Liang et al.

**Mixed independent evidence on Turnitin.**
- Hadra, Cambridge, and Mesbah (2026) tested 192 texts, 48 per category: authentic EFL student writing from before widespread generative AI, professional human-authored text, AI-generated text from GPT-4.1 and Claude 3 Opus, and 50/50 hybrid text. On a 0 to 20 / 21 to 79 / 80+ mapping, Turnitin's overall accuracy was 0.61 and macro-average recall 0.51 (Originality 0.69 and 0.60). Both struggled most with hybrid text; Turnitin scored 0.86 on humanities and 0.51 on science, and accuracy fell with length. Turnitin showed no significant EFL versus professional difference in this dataset (Fisher p = 0.50); Originality showed a borderline trend (p = 0.058). One 192-text study is not a universal accuracy estimate.
- Van Vlasselaer, Van Droogenbroeck, and Spruyt (2026) tested 160 long synthetic papers, 40 per arm: fully human, fully AI, hybrid, and "humanised". Turnitin had 0% false positives on the 40 fully human papers, none of the 40 fully AI papers scored above its 20% reporting threshold, and accuracy was 60% on hybrid and 50% on "humanised" papers. The 6 October 2026 correction says the fully AI arm used ChatGPT Deep Research (o3-based) and the "humanised" arm was a GPT-4o rewrite prompt, not a commercial humaniser tool. The texts are synthetic and the scoring predates later model updates.
- Weber-Wulff et al. (2023) tested 54 cases and 12 free tools plus Turnitin and PlagiarismCheck. No tool caught all manually edited or machine-paraphrased cases.
- Liu et al. (2024) tested 50 human, 50 ChatGPT, and 50 Wordtune-rephrased medical articles; Turnitin identified 30% of the AI-rephrased articles.
- Wang et al. (2025) used GPTZero, not Turnitin, and reported that 75% to 85% of ChatGPT-polished original research letters were flagged as AI, showing that human-written text that is polished can also be flagged.
- Barrot and Aranda (2025) tested ZeroGPT and SciSpace on 450 essays and found both limited at detecting AI-edited essays.

**Stronger:** some document-level tests on raw AI text find high detection, and Turnitin's own tests use large pre-ChatGPT corpora. Results depend heavily on model version, genre, length, editing, and threshold. Turnitin is also moving beyond the text itself. Turnitin Clarity records a Writing Report with writing time, writing sessions, pasted-text findings, AI chat activity, and a timeline playback of additions, deletions, and pastes. Where an institution uses it, the question shifts from "does this read like AI" to "how was this written over time". That is why this skill logs what the AI did and leaves the argument, the sources, and the final judgement with the writer.

## What journals, universities, and funders expect (checked 21 December 2026)

Disclosure rules differ, so the skill records what happened and tells the writer to follow the governing rule.

- **COPE:** AI tools cannot be authors. Authors who use AI in writing, images, or data must be transparent in the Materials and Methods or similar section about how the tool was used and which tool was used. Authors remain fully responsible for the content. (COPE position, last reviewed 13 February 2023, version 1 published 20 August 2024)
- **ICMJE:** authors should disclose AI-assisted tools at submission, describe in the cover letter and the submitted work how they used them, review and edit the output, and accept responsibility. AI tools are not authors, and non-disclosure may require corrective action. (ICMJE Recommendations, updated January 2026)
- **Elsevier:** basic grammar, spelling, and punctuation checks do not need a declaration, but substantive changes to sentence structure or organisation do. Authors add a separate declaration immediately before the references, naming the tool, purpose, oversight, and responsibility. Generating sections without genuine intellectual contribution is listed as inappropriate use. (Elsevier policy, updated December 2026)
- **Springer Nature:** its 2026 risk framework places grammar, language editing, readability, formatting, translation, and summarising author-written text at Green with a declaration to describe use and confirm accountability; drafting sections from author input is Amber and all AI-generated or assisted content must be labelled; generating results, discussion, claims, or interpretations independently is Red. (Springer Nature editorial policies, updated 10 September 2026)
- **Wiley and Taylor & Francis:** both permit language and copy editing with disclosure rules that vary by task and by policy page. Taylor & Francis prohibits AI first drafts of a manuscript or sections. Some publisher pages conflict with each other on whether simple copyediting needs a declaration, so check the target journal.
- **Universities:** policies differ sharply. Some allow AI proofreading only within a narrow list and require declaration in the acknowledgements; others forbid AI translation of assessed work or rewriting of arguments. Many require a specific declaration of use and extent, and some ask for prompts and dates to be retained. (For example University of Birmingham PGR guidance, University of Auckland thesis editing guidelines, University of Melbourne graduate researcher FAQs, University of Hong Kong research guidelines)
- **Funders:** UKRI asks applicants to be transparent and says minimal use such as improving English need not be disclosed; NIH says applications substantially developed by AI are not considered the applicant's original ideas. (UKRI policy published 23 September 2024; NIH notice NOT-OD-25-132, 17 July 2025)
- **Detection policy:** the disclosure rules above focus on author responsibility and accountability, not detector scores. No sampled COPE, ICMJE, or publisher policy here treats a detector score as proof of authorship, and COPE's authorship position does not make a detector score a submission requirement.

**Inference:** turning notes or an existing AI draft into finished prose is substantive editing or drafting, not basic proofreading. It should be disclosed under ICMJE, COPE, and most publisher and university rules. Basic grammar-checker exemptions do not cover a voice rewrite or structural edit.

## Figures to treat with care

- The numbers "60% accuracy on hybrid and 50% on humanised text" match Turnitin's results on the 40 hybrid and 40 "humanised" synthetic papers in Van Vlasselaer et al. (2026). Do not generalise them beyond that dataset.
- Figures such as "under 4% still flagged after humanising" and "perplexity 21.6 vs 87.3 in thesis introductions" could not be traced to a primary source. Do not repeat them.
- Do not attach Liang et al.'s 61.22% figure to Turnitin. Turnitin was not one of the seven detectors.
- Do not quote Turnitin's under-1% target without its condition ("for documents with over 20% of AI writing") or imply it covers sentence-level flags.
- Any claim that a particular rewrite will lower a detector score is a promise no one can keep.

---

## How similarity checks treat quotes and citations

From Turnitin's exclusion guides; the instructor or institution chooses which filters are on.

- Quoted text is excluded only when marked with supported quotation marks. Straight double quotation marks are the safe default. Older Turnitin exclusion definitions list straight single quotation marks as unsupported; a newer filter guide lists them as supported. Use double quotation marks.
- Indented block quotes are excluded when the file is .doc or .docx.
- Text after a heading such as References, Bibliography, or Works Cited is excluded when the bibliography filter is on. Use a literal, standard heading such as "References".
- The small-match threshold defaults to 8 words; shorter matches are not shown by the filter. Use this only to understand reports, never to hide a match.
- In-line citations can be recognised by the "exclude cited text" filter, but a cited sentence can still match if its wording was copied. A citation does not protect copied wording. Quotation marks do. An idea needs a citation even when fully reworded.

---

## Sources

Checked 21 December 2026:

- Turnitin, *Turnitin's AI writing detection capabilities FAQs* (updated 14 December 2026). https://guides.turnitin.com/hc/en-us/articles/28477544839821-Turnitin-s-AI-writing-detection-capabilities
- Turnitin, *AI writing detection model* (release notes, including December 2023, July 2024, August 2025, and October 2026). https://guides.turnitin.com/hc/en-us/articles/28294949544717-AI-writing-detection-model
- Turnitin, *Using the AI Writing Report*. https://guides.turnitin.com/hc/en-us/articles/22774058814093-Using-the-AI-Writing-Report
- Turnitin, *File requirements for an AI Writing Report*. https://guides.turnitin.com/hc/en-us/articles/28234943089933-File-requirements-for-an-AI-Writing-Report
- Turnitin, *Reviewing your Clarity submission and Writing Report*. https://guides.turnitin.com/hc/en-us/articles/36983190006413-Reviewing-your-Clarity-submission-and-Writing-Report
- Turnitin, *How exclusion filters refine the Similarity Report*. https://guides.turnitin.com/hc/en-us/articles/23539146689549-How-exclusion-filters-refine-the-Similarity-Report
- Turnitin, *Bibliography and quote exclusion definitions*. https://help.turnitin.com/sv/integrity/studenter/lti/likhetsrapporten/bibliography-and-quote-exclusion-definitions.htm
- Chechitelli, A. (2023, June 14). *Understanding the false positive rate for sentences of our AI writing detection capability*. Turnitin blog. https://turnitin.com/blog/understanding-the-false-positive-rate-for-sentences-of-our-ai-writing-detection-capability
- Adamson, D. (2023, October 26). *New research: Turnitin's AI detector shows no statistically significant bias against English Language Learners*. Turnitin blog. https://www.turnitin.com/blog/new-research-turnitin-s-ai-detector-shows-no-statistically-significant-bias-against-english-language-learners
- Liang, W., Yuksekgonul, M., Mao, Y., Wu, E., & Zou, J. (2023). GPT detectors are biased against non-native English writers. *Patterns*, 4(7), 100779. https://doi.org/10.1016/j.patter.2023.100779
- Hadra, M., Cambridge, K., & Mesbah, M. (2026). Evaluating the accuracy and reliability of AI content detectors in academic contexts. *International Journal for Educational Integrity*, 22, 4. https://doi.org/10.1007/s40979-026-00213-1
- Van Vlasselaer, M., Van Droogenbroeck, F., & Spruyt, B. (2026). Who wrote this? Evaluating the reliability of AI detection tools in higher education. *International Journal for Educational Integrity*, 22, 16. https://doi.org/10.1007/s40979-026-00226-w ; correction (6 October 2026): https://doi.org/10.1007/s40979-026-00236-8
- Weber-Wulff, D., et al. (2023). Testing of detection tools for AI-generated text. *International Journal for Educational Integrity*, 19, 26. https://doi.org/10.1007/s40979-023-00146-z
- Liu, J. Q. J., et al. (2024). The great detectives: humans versus AI detectors in catching large language model-generated medical writing. *International Journal for Educational Integrity*, 20, 8. https://doi.org/10.1007/s40979-024-00155-6
- Wang, J., et al. (2025). ChatGPT-polished writing boosts the risk of human-authored manuscripts being miscredited as AI-generated. *JAAD International*, 22, 23-25. https://doi.org/10.1016/j.jdin.2025.05.013
- Barrot, J. S., & Aranda, M. R. R. (2025). Efficacy of AI-text detection tools in distinguishing student-produced, AI-edited, and AI-generated essays. *Technology, Knowledge and Learning*. https://doi.org/10.1007/s10758-025-09884-0
- Maphoto, K. B., Giray, L., & Sevnarayan, K. (2026). Automated integrity or automated injustice? Turnitin's AI detection in multilingual writing contexts. *Assessing Writing*, 69, 101086. https://doi.org/10.1016/j.asw.2026.101086
- COPE, *Authorship and AI tools* (position statement, last reviewed 13 February 2023, version 1 published 20 August 2024). https://publicationethics.org/guidance/cope-position/authorship-and-ai-tools
- ICMJE, *Recommendations: Use of AI by Authors* (updated January 2026). https://icmje.org/recommendations/browse/artificial-intelligence/ai-use-by-authors.html
- Elsevier, *Generative AI policies for journals* (updated December 2026). https://www.elsevier.com/about/policies-and-standards/generative-ai-policies-for-journals
- Springer Nature, *AI manuscript preparation* and editorial policies (updated 10 September 2026). https://www.springernature.com/gp/policies/editorial-policies/ai-manuscript-preparation
- Wiley, *Using AI tools in your research*. https://www.wiley.com/en-us/publish/article/ai-guidelines
- Taylor & Francis, *AI policy* and *Using AI in your research and manuscript preparation*. https://taylorandfrancis.com/our-policies/ai-policy ; https://authorservices.taylorandfrancis.com/editorial-policies/using-ai-in-your-research-and-manuscript-preparations
- UKRI, *Use of generative AI in application preparation and assessment* (published 23 September 2024). https://www.ukri.org/publications/generative-artificial-intelligence-in-application-and-assessment-policy/use-of-generative-artificial-intelligence-in-application-preparation-and-assessment
- NIH, *NOT-OD-25-132* (released 17 July 2025). https://grants.nih.gov/grants/guide/notice-files/NOT-OD-25-132.html
- University of Birmingham, *GenAI thesis guidance for PGRs*. https://intranet.birmingham.ac.uk/student/libraries/research/thesis/genai-thesis-pgrs.aspx
- University of Auckland, *Third Party Editing and Proofreading of Theses and Dissertations Guidelines* (approved March 2018, reviewed 6 March 2026). https://www.auckland.ac.nz/en/about-us/about-the-university/policy-hub/research-innovation/conduct/third-party-editing-proofreading-theses-dissertations-guidelines.html
- University of Melbourne, *Writing with GenAI for Graduate Researchers: FAQs*. https://students.unimelb.edu.au/academic-support/academic-skills/graduate-research-services/genai-for-graduate-researchers-faqs
- University of Hong Kong, *Guidelines on the Responsible Use of Generative AI in Research* (8 September 2025). https://researchintegrity.law.hku.hk/guidelines-on-the-responsible-use-of-generative-ai-in-research-at-the-university-of-hong-kong/

Checked 20 December 2026:

- Dathathri, S., See, A., Ghaisas, S., et al. (2024). Scalable watermarking for identifying large language model outputs. *Nature*, 634, 818-823. https://doi.org/10.1038/s41586-024-08025-4
- Gloaguen, T., Staab, R., Minchev, K., & Vechev, M. (2026, October 21). Probing the SynthID-text deployment on Gemini APIs. ETH Zurich SRI Lab. https://www.sri.inf.ethz.ch/blog/probing-synthid-gemini-apis
- Anthropic (2026, August 14; updated September 1, 2026). *How Claude's text watermark works*. https://www.anthropic.com/news/claude-text-watermark
- OpenAI (2026, October 5; updated December 2 and December 8, 2026). *Our approach to EU text provenance rules*. https://openai.com/index/eu-text-provenance/
- Li, X., Wen, G., Chen, X., Long, Q., Jain, A., Joly, F., Lam, M., Song, Q., & Su, W. (2026, December). *textGrain: Entropy-calibrated watermarking for language model text*. OpenAI. https://cdn.openai.com/pdf/5355b4b4-9738-4fb1-9027-5c1cbbc4200c/textgrain-entropy-calibrated-watermarking-for-language-model-text-dec-2026.pdf
- Grok API documentation. *Output watermarking*. https://docs.grok.com/developers/advanced-api-usage/watermarking
- C2PA (2026). *C2PA and Content Credentials Explainer* (specification 2.4). https://spec.c2pa.org/specifications/specifications/2.4/explainer/Explainer.html
- European Commission (updated 24 July 2026). *Transparency obligations under Article 50 of the AI Act*. https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act
- Regulation (EU) 2024/1689 of the European Parliament and of the Council of 13 June 2024 (Artificial Intelligence Act), Articles 50 and 113, consolidated version of 27 July 2026 including Regulation (EU) 2026/1744. https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689
- European Commission (12 November 2026). *Guidelines on the implementation of the transparency obligations for certain AI systems under Article 50 of Regulation (EU) 2024/1689*, C/2026/6005. https://eur-lex.europa.eu/eli/C/2026/6005/oj/eng
- European Data Protection Supervisor. *Digital content provenance and authenticity* (TechSonar). https://www.edps.europa.eu/our-work/our-role-technology-monitoring/techsonar/digital-content-provenance-and-authenticity_en
- Wikipedia, *Signs of AI writing* (WikiProject AI Cleanup), for the pattern catalogue. https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
