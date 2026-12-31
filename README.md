# probe-ARC

Classify tender documents with a local LLM and break them down into their RFx anatomy. Design and general conditions
come from [quackflow-F14](https://github.com/LilianDK/quackflow-F14).

```
Browser ──► app (FastAPI, :8765) ──► extractor (FastAPI, :8001)   documents → text with location
                     ├────────────► local LLM /v1/chat/completions and /v1/embeddings
                     └────────────► reranker (llama.cpp, :8080)     re-sort matches in the chat
```

## Getting started

```bash
docker login dhi.io         # once, with a free Docker account
cp .env.example .env        # fill in LLM_BASE_URL and LLM_MODEL
docker compose up -d --build
```

App and extractor build on [Docker Hardened Images](https://docs.docker.com/dhi/). They contain neither a shell nor apt (pip is included in the base image) and run
as the user `nonroot` (65532) instead of root. On Linux this user must be allowed to write to `data/`, also after an update from
a version before 0.17.0: `sudo chown -R 65532:65532 data`. Alternatively, set `APP_USER` in `.env` to your own user,
for example `1000:1000`. Nothing needs to be done with Docker Desktop.

Then open http://localhost:8765. If quackflow-F14 runs on the same computer, set a different `APP_PORT` in `.env`.
The LLM is configured in `.env`: `LLM_BASE_URL`, `LLM_MODEL` and, if needed, `LLM_API_KEY` (Ollama, LM Studio, vLLM or any other
OpenAI-compatible API). `LLM_JSON_MODE=false` helps if the server does not know `response_format`, `LLM_VERIFY_SSL=false` with
self-signed certificates. Run `docker compose up -d` after a change. This is the default:
in the admin view, address, model and API key can be overridden under **AI connection** without a restart and also be reset there.

The chat additionally needs an embedding model; with Ollama, run `ollama pull bge-m3` once. See [Chat with the documents](#chat-with-the-documents).

## Languages

The interface is available in German and English, on the main page and in the opportunity file. The button in the header shows the language you can
switch to (“EN” or “DE”). The browser remembers the choice for both pages; without one, the app starts in German. Switching keeps everything that has been typed.

- The switch covers the interface, the messages of the server, numbers, dates and the release notes.
- What people enter is translated in both directions, see below. Everything the AI wrote (summaries, findings, questions, answers) and prompts stay as they are. The prompts are German, so evaluations are
  in German whatever language is selected. Management reports and downloaded files stay in German.

German is the language in the code. The English texts are in `app/static/js/lang-en.js` (German text → English text), and `app/static/js/lang.js`
applies them to the page. Elements with `translate="no"` are never translated. `tests/test_lang.py` fails if a text of the pages or a message of the
server has no English version.

### Translation of the entries

In what people enter, German and English have equal rank. Whoever changes a text in one language makes it the source, and the connected LLM overwrites the other version in the background. A translation never starts another one.

- **Opportunity file:** values on the cover sheet and answers in the question catalogue that were entered by hand, text fields of the risk catalogue, notes, and descriptions of the checklist that were edited by hand.
- **Settings:** names and questions of the cover sheet fields, topics and questions of the question catalogue, names and descriptions of the worklist categories, and field names of the risk catalogue template.
- **Not translated:** uploaded documents, everything the AI wrote, criteria, anatomy and prompts, reference documents, values of dropdowns, own rows of the worklist (their text identifies them) and the chat, because a delay there would disturb the conversation. Entries of fewer than three words are the same in both languages.
- **The AI uses the original:** the app stores the wording someone wrote. When the AI answers a question of the cover sheet or the catalogue, it receives this wording, whatever the language of the interface. The translation is only for display.
- **Without a model:** the text is saved, both languages show the original, and the page says “Übersetzung ausstehend” (translation pending). The app tries again after every save and every 5 minutes. Texts from before this function count as German and are translated the same way.
- **Check:** an answer that is empty, far too long or short, or that has lost a number is rejected, and the translation stays pending until the next restart or change.
- **Lineage:** `data/translations.db` records source, translation, direction, time, model and prompt version of every translation. There is no login, so no person is recorded. The pages show the list under “Übersetzungen” (translations), the API under `GET /api/opportunities/{id}/translations` and `GET /api/translations/{cover|catalog|worklist|risks}`. The server log contains direction, model and prompt version, but neither texts nor IDs. If an opportunity file is deleted, its translations are deleted as well.
- **API:** the header `X-Language: de` or `en` sets the language of these texts in requests and answers, without it German applies.

The rules and the prompt are in `app/bilingual.py`, the storage is in `app/bilingual_texts.py`, and `app/translations.py` connects both to the data of the app.

## Sequence

1. **Upload:** PDF, Word (.docx), Excel (.xlsx), text or ZIP. One ZIP is one tender, and so are files selected together.
2. **Classify:** The AI looks for passages that point to an RFI or RFP and uses them as reasons for the classification. Every quote is looked up in the
   original text. If it is not there, it is discarded. The text from the document is shown with name and location.
3. **Break down:** Every paragraph is assigned to the matching parts of the anatomy, also to several. Whatever fits nowhere is under “Not assigned”.
4. **Output documents:** For every part, a summary and an interpretation with sources are created. “Download documents” delivers a ZIP with
   one folder per part containing Word files for evaluation, question list, critical review and legal prediction.
5. **Critical review:** In the contract terms, the AI marks unfavourable clauses such as penalties and liability, with risk, wording
   and recommendation. Findings without a verifiable quote are discarded. With a review prompt, this also works for other parts.
   The review is a reading aid; it can overlook clauses and does not replace legal advice.
6. **Comparison with earlier legal comments:** Under **Earlier legal comments**, comments from old contract reviews are uploaded per
   organisation (PDF text and PDF comments). From these, the AI predicts to which clauses Legal will object, and names
   risk and options (avoid, reduce, transfer, accept). Every prediction names the earlier objection it is
   based on. The prompt can be changed. The comparison runs for parts with a review prompt.
7. **Bidder questions:** For every part, the AI looks for incomprehensible, contradictory or missing information and words bidder questions about it with
   the location. It knows statements from the other parts only in summarised form, so check before sending
   whether a question has already been answered elsewhere.
8. **Overview:** At the end there is a summary of what the tender is about, with a suggestion for the entry in
   [spotter-ARC](https://github.com/LilianDK/spotter-ARC). After checking it, you download it as a file and upload it in spotter-ARC.
   This is also possible later, in the opportunity file under “spotter-ARC”.
9. **Management report:** An HTML file with two pages to page through (buttons, arrow keys, swiping), printable in landscape on A4 (more than two sheets with a very large amount of information).
   Page 1 is the content analysis, page 2 the contract analysis. When the file for spotter-ARC is downloaded, the report is stored under `data/reports/` and linked in the entry in
   spotter-ARC. It is also in the downloaded ZIP. Each of the 19 components has its own prompt that can be changed.
10. **Chat:** In the “Chat” tab the AI answers questions about the documents, including follow-up questions, every statement with its source. This works as soon as the
    text has been extracted, even while the evaluation is still running.
11. **Opportunity file:** Every evaluation is stored under `data/opportunities/` and can be opened as a page of its own, as the working basis for the
    bid. Requirements, evidence, deliverables and bidder questions each have a status and a note. The worklist shows all the information collected,
    not just the at most five entries per component from the report. At the front is a cover sheet made up of the title and custom fields. The admin creates them directly on
    the cover sheet or under **Opportunity file: bid cover sheet** on the main page, each with a question that the chat answers after the evaluation. Values changed by hand are kept
    when the sheet is filled in again. The cover sheet has two columns: for every field the admin chooses 1 (left), 2 (right) or 3 (across both) and sees on the right what the A4 sheet looks like. In the opportunity file, the tab **Cover sheet** shows it with the values.
12. **Worklist:** It is in the opportunity file and is divided into categories that the team adds or removes for every tender. After the evaluation the
    AI reads all documents once more and lists the documents and passages concerned for every selected category, with a description of what needs to be checked and
    clarified. If a document has several passages, each gets its own row. Descriptions can be changed; a new run leaves changed ones as they are and
    keeps entries with a status or note. Requirements, bidder questions and contract risks go into the category whose passages name the same paragraphs, otherwise into
    the one for their part of the RFx anatomy, and finally under “Other”. They can be moved in the list view.
    The status goes from 0 % (identified) through 25 % (in progress), 50 % (in QA) and 80 % (in approval) to 100 % (done), and the progress of a category is the
    average of its entries. If a category is removed, edited entries stay visible in another one. Custom rows are possible in every category. The
    Excel export always contains the whole list. The admin changes name, categories and what the AI looks for in each category under **Opportunity file: worklist**.
13. **Question list:** Under **Question list** the admin stores questions that the chat answers after every evaluation. Excel (.xlsx), CSV and
    text with one question per line can be uploaded. The column “Frage” is the question, “Thema” groups them. Without a heading, the column with the most text counts. The answers are in the
    opportunity file with their source. Answers changed by hand are kept, even if the question disappears from the list. If a question changes, its answer counts as open again.
    A question can have a reference document whose text the admin pastes there. The AI searches it separately from the tender and gets at
    most half of `kontext` from the steering file from each of the two. If the text is missing, the question is not asked.
14. **Risk register:** Every opportunity file contains a risk register that the team fills in by hand. The admin defines which fields a risk has under
    **Risk register: template**: name, order and type (text with one or several lines, number, date, dropdown with custom values). The template applies to all
    tenders. If it changes, values already entered are kept: if a value no longer fits the field or the field no longer exists, it is shown as a former value
    at the risk. This also applies when a dropdown value is renamed. The risks from the evaluation remain in their own sections.

The menu **Tenders** in the header leads to all stored opportunity files.

Parts, assignment and prompts can be changed under **RFx anatomy and prompts**, the characteristics of the classification under **Criteria for RFI and RFP**.
They can only be changed in the admin view. You switch at the top right, on the main page and in the opportunity file; after every load the non-admin view applies, which only displays everything.
After changing a prompt, a single part can be created again.

## Chat with the documents

Sequence (RAG):

1. **Read in:** After extraction, the app cuts every document into overlapping chunks and calculates embeddings. Metadata per chunk: document,
   file type, page, section or sheet, position, paragraphs and the share in every part of the RFx anatomy as soon as the paragraphs have been assigned.
2. **Assign the question:** The AI words the question so that it stands on its own, names search terms and recognises the matching parts of the anatomy. The search then only covers
   those. If the assignment is uncertain, too few chunks remain or no answer is found there, the search covers everything.
3. **Search:** Embeddings (meaning) and BM25 (words) run together, then the reranker re-sorts the best chunks.
4. **Answer:** The best chunks go to the language model. If the documents fit into one request as a whole, the search is skipped.

| What | Where |
| --- | --- |
| Embedding model | Helm values `embedding`, locally `EMBED_MODEL`, `EMBED_BASE_URL`, `EMBED_API_KEY`. Default: `bge-m3` on the server of the language model |
| Reranker | Helm values `reranker`, locally `RERANK_MODEL`, `RERANK_BASE_URL`, `RERANK_API_KEY`. Default: `bge-reranker-v2-m3` as a separate service |
| Chunk size, overlap, weighting, top x, filters, token limits | steering file [`charts/probe-arc/steering.toml`](charts/probe-arc/steering.toml) |
| System prompt | interface, **Chat with the documents**, in the admin view |

- Ollama has no rerank API. Therefore the chart (`reranker.deploy: true`) or Docker Compose starts a small llama.cpp server. It runs on
  the CPU, may use up to 3 GB of memory and loads around 640 MB from `huggingface.co` at startup. Without this access, enter your own server with `/rerank`,
  for example vLLM (`reranker.deploy: false` and `reranker.baseUrl`).
- If the embedding model or the reranker fails, the chat answers without this stage and says so below the answer.
- Embeddings are only kept in memory. After a restart or with a different model, they are recalculated with the next question.
- `app/static/js/chat.js` is a self-contained building block and can also be embedded in other pages with `mountChat(element, …)`.

## Limits

- The chat only sees the chunks found. Questions that require a complete list (“all mandatory requirements”) may be answered incompletely.
- It is checked that the source of a chat answer exists, not whether the AI reproduces it correctly. Text in the documents can influence answers.
- Percentages on chunks are shares of text. The confidence for recognised parts is a self-assessment by the AI. Neither is a probability.
- Tokens in the chat are estimated.

- Scanned PDFs without a text layer are not read (no OCR), nor are old Office formats (.doc, .xls).
- The location is the page for PDF, the heading for Word, the sheet for Excel and the line range for text.
- Stored reports can be read without a sign-in by anyone who knows the link. They are only deleted by hand in `data/reports/`.
- The link uses `PUBLIC_URL`. Without this value, the address under which the interface is open applies, so with `localhost` only on this computer.
- “Check number” in the report means: a number in the entry does not occur in the given source.
- Legal objections read in are in plain text in `data/legal.json` and visible to all users of the installation.
- Comments in Word files (balloons) are not read; save such files as PDF with comments first.
- Automatically generated numbers in Word files (outline, lists) are not in the extracted text. Such clauses appear
  without a number, and the location then only names the heading.
- For statements in summary and interpretation, it is checked that the source exists, not whether the AI interprets it correctly.
- An opportunity file contains evaluation, notes and the extracted text of the documents in plain text, not the original files. It is visible to all users of the
  installation, who can also change and delete it. The chat history is not stored.
- On the cover sheet, it is checked that the source exists, not whether the answer is right. Every field costs up to three additional AI requests during the evaluation, more with an extended search.
- The question list has at most 500 questions. Each costs as many AI requests as a field of the cover sheet, one more with a reference document. Texts of the reference documents are
  in plain text in `data/question_catalog.json` and visible to all users of the installation.
- A risk register has at most 1000 entries, the template at most 50 fields. The register is not filled in by the AI and is not part of the Excel export of the worklist.
- Evaluating again only works while the tender is in the list on the main page. After reloading, upload the documents again, which results in a new opportunity file.
- After a new evaluation, entries can be worded differently. Their status and notes then remain in the worklist, marked as coming from an earlier evaluation.
- There is no sign-in. Settings apply to all users of the installation.
- **Known weakness, deliberately chosen for the prototype:** Admin view and non-admin view only separate the displays; they are no protection.
  Anyone can switch to the admin view without a password, the server checks no role, and it is not recorded who changed a prompt.
  Before productive use, the role should come from the sign-in of the parent app and be checked on the server.
- probe-ARC and spotter-ARC do not talk to each other directly. The entry goes across as a file: download it here, upload it in spotter-ARC (0.10.0 or later) under “File from probe-ARC”.
- The connection entered under **AI connection** is stored in plain text including the API key in `data/llm_connection.json`, readable only for the user of the app. The interface
  never gets the key back, and with a new address it is discarded. Because there is no sign-in, however, anyone with access to the interface can change the
  address. The texts of the documents then go there. If you do not want this, you have to restrict access to the app.
- Embeddings and reranker keep using the addresses from the configuration, even if a different language model is entered under **AI connection**.
- The `data/llm.json` from versions up to 0.2.0 is not read and is deleted at startup.
- If Langfuse is switched on, document contents go there, except with `LANGFUSE_LOG_CONTENT=false`.
- Long documents are split into packages of `LLM_CHUNK_CHARS` characters. With Ollama, `OLLAMA_CONTEXT_LENGTH` should be at least 16384.

## Development

```bash
pip install -r extractor/requirements.txt -r app/requirements.txt pytest
python -m pytest tests
(cd extractor && uvicorn main:app --port 8001) &
(cd app && DATA_DIR=../data LLM_BASE_URL=http://localhost:11434/v1 uvicorn main:app --port 8765 --reload)
```

The code is arranged by task:

| Location | Content |
| --- | --- |
| `app/api/` | endpoints of the app, one file per task. Only what concerns HTTP is here |
| `app/models/` | data models of the endpoints |
| `app/llm/` | one file per task for the language model with request, answer format and validation of the answer, plus the search for the chat (`retrieval.py`) |
| `app/chunks.py`, `app/search.py`, `app/steering.py` | chunks, hybrid search and steering file for the chat |
| `app/documents/` | files to download: Word, Excel, ZIP and management report (look: `templates/`) |
| `app/storage/` | everything stored in `data/`: settings, opportunity files, legal comments and reports |
| `app/defaults.py` | default texts: criteria, parts of the anatomy and all prompts that can be changed in the interface |
| `app/static/js/panels/` | collapsible sections on the left, shared code in `editor.js` |
| `app/static/js/analysis/` | sequence of an evaluation |
| `app/static/js/viewer/` | view on the right, one file per tab |
| `app/static/js/chat.js`, `ask.js` | chat as a self-contained building block: display and sequence of a question |
| `app/static/js/opportunity/` | separate page of an opportunity file (`opportunity.html`), the worklist in `worklist/` |
| `app/static/js/lang.js`, `lang-en.js` | language button and English texts |
| `extractor/` | extract text from PDF, Word, Excel and text files |

`tools/mock_llm.py` replaces the LLM for trying out the interface. The look is in `app/static/css/theme.css`.
The garbage robot in the background is in `app/static/css/roamer.css` and can be switched off at the top right.
The version number is in `app/VERSION` and is increased with every change. The release notes behind the info icon are in
`app/static/release-notes.md` (German) and `app/static/release-notes.en.md` (English) and can be edited directly on GitHub: `## heading`, followed by points with `- `. Both files get an entry for every version. After saving on
`main`, GitHub builds new images.

The SBOM (CycloneDX 1.6) in `sbom/` shows which packages in which version and with which licence are in the images, one file per image:
app, extractor and the third-party image of the reranker (llama.cpp). GitHub Actions renews them after every build on `main`. Not included are
libraries built into Python packages, such as PDFium, and models: that of the reranker, which is loaded at startup, and those on the server of the language model.

## Kubernetes

Chart: `charts/probe-arc`, Argo CD: `argocd/application.yaml`. GitHub Actions builds the images on a push to `main`, uploads them to Docker Hub
and enters the tag into the values. This requires the repository, the secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` (also used for the base images on `dhi.io`) and
optionally the Kubernetes secret `probe-arc-secrets` (`LLM_API_KEY`, `EMBED_API_KEY`, `RERANK_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`). Address and model are in the values under `llm` and can be overridden in the interface.
An evaluation sends many individual requests. The timeout of the platform (HTTPRoute or gateway, not part of this chart)
must be long enough for a single LLM answer. Otherwise the gateway stops with “Error 504”, although the app itself waits up to `llm.timeout` seconds.

## Licence

MIT, see [LICENSE](LICENSE).
