## 0.19.0 (31 December 2026)
- New: what people enter is now available in German and English. Whoever changes a text in one language overwrites the other version. Your own language model translates in the background and catches up on what is left over without a connection
- In the opportunity file this applies to the cover sheet, answers in the question catalogue, risks, notes and descriptions in the checklist, and among the settings to cover sheet fields, question catalogue, categories and the risk catalogue template
- Under “Translations”, every translation is listed with source, direction, time, model and prompt version
- The AI still receives questions exactly in the wording someone wrote. Its own texts, criteria and prompts are not translated
- Packages unchanged

## 0.18.0 (31 December 2026)
- New: the whole application is now available in English as well. The button “EN” or “DE” at the top right switches the language, and the browser remembers the choice. Evaluations stay in the language in which the AI wrote them
- Packages unchanged

## 0.17.2 (31 December 2026)
- Nothing changes in how the app is used. In the source code, every data field now says what it means. The data catalogue of KIMS-F14 reads it from there
- Packages unchanged

## 0.17.1 (30 December 2026)
- A notice at the top of every page now says that probe-ARC is a prototype and that user-centred tests are under way
- Packages unchanged

## 0.17.0 (30 December 2026)
- Security: app and extractor now run on hardened Docker images (Docker Hardened Images), as Bloodhound does. They contain no shell and no apt (Debian's package manager) and no longer run as root. Python's pip is still included in the base image
- Nothing needs to be changed in the cluster. Anyone running probe-ARC with Docker Compose on Linux has to release the `data` folder for the new user once; the steps are in the README
- To build it yourself, `docker login dhi.io` is needed once, with a free Docker account
- Python packages of the app unchanged. The system packages now come from the hardened Debian 13

## 0.16.1 (30 December 2026)
- Large PDFs: even with 300 densely written pages, extraction now needs only around 100 MB of memory instead of almost 4 GB. Previously the extractor could crash with as few as 80 such pages. It is also somewhat faster, and very large files have up to ten minutes instead of two
- A running evaluation survives the restart of the app during an update: it waits up to five minutes, shows “probe-ARC is restarting, it will continue in a moment” and carries on at the same point. Previously it stopped with “Error 503”. Large documents were affected more often because their evaluation takes longer
- The app does not repeat anything on its own that was saved or created by hand. It then says that it is restarting
- Packages unchanged

## 0.16.0 (30 December 2026)
- New: the entry for spotter-ARC is now downloaded as a file and uploaded in spotter-ARC under “File from probe-ARC”. This replaces the direct transfer; a connection between the applications is no longer necessary. It requires spotter-ARC 0.10.0 or later
- This works directly after the evaluation and later in the opportunity file. The management report is linked as before
- The settings `SPOTTER_URL` and `spotter.baseUrl` have been removed
- Packages unchanged

## 0.15.1 (25 December 2026)
- Saved tenders can now also be transferred to spotter-ARC later: the opportunity file, which opens from the “Tenders” menu, has a section “spotter-ARC” for this. Previously this was only possible directly after the evaluation
- As before, the details are prefilled and can be changed, and nothing is created until you click OK. This works in both views
- Packages unchanged

## 0.15.0 (25 December 2026)
- New: under “AI connection” the admin enters the address, model and API key of a language model. This applies to everyone immediately and without a restart, and also after an update. “Reset to configuration” restores the preset model
- The API key is no longer shown after saving and is only sent to the address it was entered for
- “Error 504” now names the cause: the language model took longer than the gateway in front of probe-ARC waits
- Models that do not accept a temperature work as well
- Packages unchanged

## 0.14.1 (24 December 2026)
- Header: the info icon next to the version number is now as tall as the number and sits on the same line. It remains easy to click
- Packages unchanged

## 0.14.0 (24 December 2026)
- Bid cover sheet as an A4 sheet on the right: when creating and changing the fields, the admin sees there what it looks like. Every input appears immediately. This replaces the small preview next to the fields
- The opportunity file has a “Cover sheet” tab on the right for everyone, with the values of the tender
- Packages unchanged

## 0.12.0 (24 December 2026)
- Bid cover sheet in two columns: the admin gives every field a 1 (left column), 2 (right column) or 3 (across both columns). A preview shows how the fields are placed on the A4 sheet
- Screen and printout follow this arrangement, and printing is on A4. On narrow screens the fields are placed below each other
- Existing fields are initially placed alternately on the left and right
- Packages unchanged

## 0.10.0 (24 December 2026)
- Create the bid cover sheet directly in the opportunity file: the admin view now has “Create cover sheet” and “Edit cover sheet” there. The fields still apply to all tenders
- The opportunity file also lets you switch between admin and non-admin view at the top right
- On the main page, “Bid cover sheet” and “Worklist” are two separate sections; previously the fields of the cover sheet were below the categories
- Packages unchanged

## 0.9.1 (24 December 2026)
- The entire code of the app and interface has been rearranged: smaller files, less duplication. Usage and results stay the same, and saved tenders and settings remain valid
- Chat: searching very large documents no longer blocks the app, and others can keep working in the meantime. It is also faster and finds the same as before
- The SBOM now also covers the image of the reranker
- Packages unchanged

## 0.9.0 (24 December 2026)
- New: risk register in every opportunity file. The team enters risks by hand, and every input is saved immediately and applies to everyone
- In the template the admin defines which fields a risk has and their type: text, number, date or dropdown with custom values. A suggestion with eight fields is already in place
- Nothing is lost if the template changes: whatever no longer fits stays visible with the risk as a former value
- Packages unchanged

## 0.8.0 (23 December 2026)
- New: question list. The admin uploads it as Excel, CSV or text or enters the questions by hand, grouped by topic if desired
- After every evaluation the chat answers the questions from the documents. The answers are in the opportunity file with their source and can be changed by hand. The evaluation therefore takes longer with every question
- A question can have a reference document: the admin pastes its text directly at the question. Sources from it are called [R1] and are separate from those of the tender. The text does not go into the chat about the tender
- A placeholder question with a reference document is already in place. It is not asked as long as the text is missing
- Packages unchanged

## 0.7.0 (23 December 2026)
- Every opportunity file starts with a cover sheet: the admin creates the fields, each with a question. The chat fills them from the documents, with source and editable by hand. There are no fields to begin with
- Worklist by category, from “Contractual terms” to “Other”, or as a table. Categories can be added and removed for each tender without losing anything that was edited. The admin changes the name and the categories
- For each category the AI lists the documents and passages concerned and describes what needs to be checked and clarified, with source and editable by hand. The evaluation therefore takes longer, because the AI reads all documents once more
- Status with colour instead of a tick: 0 % identified, 25 % in progress, 50 % in QA, 80 % in approval, 100 % done. This gives the progress per category. Existing ticks become 100 %
- Custom rows in every category, for example partners, references, people or tasks
- Export of the worklist as an Excel file, with the colours of the status
- New package in the app: openpyxl 3.1.5 for the Excel export, previously only in the extractor

## 0.6.0 (23 December 2026)
- New: after the evaluation every tender gets an opportunity file, a page of its own as the working basis for the bid: assignment, dates, evaluation criteria, worklist, bidder questions, contract risks and RFx anatomy
- Requirements, evidence and bidder questions can be ticked off there and given a responsibility or note, shared by everyone
- The chat with the documents is also available in the opportunity file
- New “Tenders” menu in the header with all tenders evaluated so far, also after reloading
- For this, the extracted text of the documents is now stored, visible to all users of the installation. The original files are not stored.
- Packages unchanged

## 0.5.0 (23 December 2026)
- New “Chat” tab: ask questions about the uploaded documents, and every statement refers to its passage
- When uploading, the documents are cut into overlapping chunks and embedded. Every chunk knows its document, page or section, position and its share in the parts of the RFx anatomy
- The AI recognises which parts of the anatomy a question belongs to and searches there first: hybrid with embeddings and BM25, then a reranker sorts the results
- The system prompt of the chat is visible and can be changed in the admin view
- New [steering file](https://github.com/LilianDK/probe-ARC/blob/main/charts/probe-arc/steering.toml) for chunk size, overlap, weighting, top x and token limits
- Before use: provide the embedding model bge-m3 on the AI server. The reranker runs as a new, third service with llama.cpp and loads its model from Hugging Face at startup
- Python packages unchanged. The image of the reranker is not part of the SBOM

## 0.4.1 (22 December 2026)
- Two views, switchable at the top right: non-admin (default) sees prompts and criteria, admin can also change them
- Known weakness: switching works without a password and is no protection. This is sufficient for the prototype.

## 0.3.6 (22 December 2026)
- Write requests from other websites are rejected
- Packages updated: FastAPI with Starlette, python-multipart and pdfplumber with pdfminer.six

## 0.3.5 (22 December 2026)
- For every version a [bill of materials (SBOM)](https://github.com/LilianDK/probe-ARC/tree/main/sbom) with all packages, versions and licences is created automatically
- All features as user stories, at the end of these release notes

## 0.3.4 (22 December 2026)
- Code split up and tidied. Interface, prompts and results stay the same.

## 0.3.3 (22 December 2026)
- New icon in the browser tab: the garbage robot in the same style as firefly-ARC

## 0.3.2 (22 December 2026)
- A garbage robot drives through the background and is also the new icon in the browser tab. It can be switched off at the top right.
- Release notes via the info icon next to the version number

## 0.3.1 (22 December 2026)
- An AI connection saved earlier in the interface is deleted at startup

## 0.3.0 (22 December 2026)
- The AI connection is now only set in the configuration

## 0.2.0 (22 December 2026)
- Management report with content and contract analysis to page through
- A separate, editable prompt for every component of the report
- Link to the report in the entry of spotter-ARC

## Scope of features as user stories
All features contained in the application (as of 0.3.4), described as if they were requirements for an in-house development. The roles are assumptions, because the application has no user roles: **bid management** works on tenders, **contract review** reads the contract terms, **management** decides on participation, **operations** provides the application.

## A. Uploading documents
- **A1 Upload files:** As bid management I want to upload PDF, Word, Excel and text files by dragging or clicking, so that I can start without preparation. Done when .pdf, .docx, .xlsx, .txt, .md and .csv are accepted, other file types are rejected with a message and the evaluation starts by itself.
- **A2 Upload ZIP:** As bid management I want to upload a ZIP archive, so that I do not have to unpack procurement documents one by one. Done when subfolders and ZIPs within the ZIP (up to two levels deep) are read and skipped files are named with the reason.
- **A3 Combine files:** As bid management I want files that belong together to count as one tender, so that I get a joint result. Done when every ZIP and every joint selection of single files results in exactly one tender.
- **A4 Extract text with location:** As bid management I want to see the location of every text, so that I find it in the original. Done when the page is given for PDF, the heading for Word, the sheet for Excel and the line range for text.
- **A5 Upload limits:** As operations I want to limit large uploads, so that the server stays stable. Done when files above the configurable limit (default 50 MB) are rejected and a ZIP yields at most 500 files and 100 MB unpacked.

## B. Controlling the evaluation
- **B1 See progress:** As bid management I want to see which step is currently running, so that I can estimate the waiting time. Done when the table shows the classification, the number of passages and the current step for each tender.
- **B2 Several tenders:** As bid management I want to upload several tenders one after the other, so that I do not have to wait for each one. Done when they are processed in sequence and I can switch between the results.
- **B3 Survive partial errors:** As bid management I want to get a result despite individual errors, so that the whole evaluation is not lost. Done when unreadable files and unusable AI answers appear as a note and the rest carries on. Only an outage of the AI server stops the evaluation.
- **B4 Repeat and clear:** As bid management I want to restart an evaluation or clear the list, so that I start cleanly after changes. Done when “Evaluate again” recalculates everything and “Clear” ends running evaluations.

## C. Classification as RFI or RFP
- **C1 Classify:** As bid management I want to know whether a tender is more of an RFI or more of an RFP, so that I plan the effort correctly. Done when the result is “closer to RFI”, “closer to RFP” or “unclear”.
- **C2 Reasoning with evidence:** As bid management I want reasoning with quoted passages, so that I can follow the classification. Done when every piece of evidence names quote, document, location and direction, and decisive evidence is separated from other evidence.
- **C3 Check quotes:** As bid management I want to see only real quotes, so that I do not trust an invented passage. Done when every quote is looked up in the original and otherwise discarded, and the number of discarded passages is shown.
- **C4 Warning in case of doubt:** As bid management I want to be warned when the classification is shaky, so that I look more closely. Done when a note appears as soon as the reasoning names no evidence or deviates from the majority of passages.
- **C5 Change criteria:** As bid management I want to view and change the criteria for RFI and RFP, so that they match our understanding. Done when changes apply from the next evaluation and can be reset to the default.

## D. RFx anatomy
- **D1 Break down by section:** As bid management I want the documents to be divided by topic, so that I quickly find what I need even in a single large document. Done when every paragraph is assigned to one or more parts and the rest is under “Not assigned”.
- **D2 Predefined parts:** As bid management I want to start with ready-made parts, so that I do not have to set anything up. Done when participation instructions, statement of work, contract terms, prices and remuneration, and suitability and evaluation are available.
- **D3 Summary and interpretation:** As bid management I want to read for each part what it says and what it means, so that I do not have to read everything myself. Done when both appear separately and every statement refers to its sources or is marked “no source”.
- **D4 Adjust parts and prompts:** As bid management I want to add, rename and remove parts and change their prompts, so that the evaluation suits our tenders. Done when description and prompts for summary, questions and review can be edited and reset for each part.
- **D5 Recreate a single part:** As bid management I want to recreate only one part after changing a prompt, so that I do not wait for the whole evaluation. Done when the other parts stay unchanged.

## E. Bidder questions
- **E1 Question list per part:** As bid management I want ready-made bidder questions on unclear, contradictory or missing information, so that I can send them to the client after checking them. Done when every question has a topic, reason and location and can be understood without further context.
- **E2 Avoid unnecessary questions:** As bid management I do not want duplicate questions or ones that have already been answered, so that the catalogue stays short. Done when statements from the other parts are taken into account and identical questions from long parts are merged.

## F. Critical contract review
- **F1 Find unfavourable clauses:** As contract review I want unfavourable clauses such as penalties and unlimited liability to be marked, so that I know what I have to read closely. Done when every finding shows risk (high, medium, low), problem and verified wording, plus the clause number if it is in the text, and high risks are at the top.
- **F2 Dealing with the risk:** As contract review I want concrete options for every finding, so that I know more than just the problem. Done when ways to avoid, reduce, transfer or accept are suggested.
- **F3 Extend the review to other parts:** As contract review I want other parts to be reviewed critically as well, so that hidden risks are noticed. Done when a part is reviewed as soon as it has a review prompt, and otherwise not.

## G. Comparison with earlier legal comments
- **G1 Read old comments:** As contract review I want to upload comments from earlier reviews, so that known pain points do not have to be searched for again. Done when objections from text and PDF comments are stored with a verified quote, but the file itself is not.
- **G2 Manage per organisation:** As contract review I want to view and remove objections per organisation, because each one objects to different points. Done when I can choose all, one or no organisation for the comparison.
- **G3 Predict objections:** As contract review I want to know in advance which clauses Legal is likely to object to, so that I can react early. Done when every prediction names probability, expected objection, risk, options and the earlier objection it is based on.
- **G4 Change the prompt:** As contract review I want to see and change the prompt for the comparison, so that I can control what is looked at. Done when it can be saved and reset to the default.

## H. Overview and management report
- **H1 What it is about:** As management I want a short summary of the whole tender, so that I can place it quickly. Done when it says who is looking for what, for which purpose, to what extent and by when, as far as this is in the documents.
- **H2 Report with two pages:** As management I want a report with one page on content and one on the contract, so that I can decide on participation. Done when it can be paged with buttons, arrow keys and swiping, printed on A4 and opened without the application.
- **H3 Contents of the report:** As management I want the decisive points at a glance, so that I do not have to read the individual evaluations. Done when 19 components from task, scope and dates to liability, contractual penalties and termination appear with at most five entries each and sources.
- **H4 Recognise uncertain numbers:** As management I want to see which numbers are not backed by evidence, so that I do not decide on a wrong basis. Done when “Check number” appears as soon as a number does not occur in the given source.
- **H5 Change the prompts of the report:** As bid management I want to control every component with its own prompt, so that the report suits our decisions. Done when the prompts can be reset and the report can be recreated on its own.

## I. Entry in spotter-ARC
- **I1 Suggest an entry:** As bid management I want a completed suggestion for spotter-ARC, so that I do not have to retype anything. Done when title, client, submission deadline, volume and note are prefilled as far as known and can be changed.
- **I2 Hand over as a file:** As bid management I want to download the checked entry as a file and upload it in spotter-ARC, so that the handover works without a connection between the applications. Done when spotter-ARC accepts the file and rejects a title that already exists.
- **I3 Link the report:** As management I want to open the report from spotter-ARC, so that I do not have to look for it. Done when it is stored at an unguessable address during the download and linked in the entry.

## J. Sources and documents
- **J1 Jump to the passage:** As bid management I want to jump from every source directly to the original, so that I can check statements quickly. Done when the right page appears for PDF, and the text with the highlighted passage for other files.
- **J2 Download documents:** As bid management I want all results as files, so that I can pass them on and edit them. Done when a ZIP is created with one folder per part and Word files for evaluation, question list, critical review and legal prediction, plus overview, classification and management report.

- **J3 Ask the documents:** As bid management I want to ask questions about the documents, so that I do not have to search myself. Done when the answer comes only from the documents, every statement names its source, follow-up questions are understood and missing answers are reported as such.
- **J4 Follow the search:** As bid management I want to see what an answer is based on, so that I can judge it. Done when recognised parts of the anatomy, search terms, chunks used with metadata and failed search stages are shown and I can limit the search to one part myself.
- **J5 System prompt of the chat:** As an admin I want to see and change the system prompt of the chat, so that the answers suit our work. Done when it applies from the next question and can be reset.

## K. Interface
- **K1 Light and dark:** As a user of the application I want to switch between light and dark mode, so that I can read comfortably. Done when the browser remembers the choice and the system setting applies at first.
- **K2 Garbage robot:** As a user of the application I want to be able to switch off the garbage robot in the background, so that it does not distract me. Done when the browser remembers the choice.
- **K3 Version and news:** As a user of the application I want to see the version and the release notes, so that I know what has changed. Done when the version is at the top and the info icon opens the release notes.
- **K4 Expanded sections:** As a user of the application I want to expand and collapse settings, so that the page stays clear. Done when the state is the same after reloading.
- **K5 Two views:** As an admin I want to change prompts and criteria only in a separate view, so that nobody changes them by accident. Done when the non-admin view applies after every load, shows everything but allows no changes, and I can switch at the top right.

## L. Operations
- **L1 Local language model:** As operations I want to connect our own language model through an OpenAI-compatible API, so that we decide ourselves where document contents go. Done when address, model, key, timeout and package size are in the configuration and cannot be changed in the interface.
- **L2 Show status:** As operations I want to see whether text extraction and language model are reachable, so that I can narrow down faults quickly. Done when the status is at the top of the page and a missing model is reported with a hint for solving it.
- **L3 Long documents:** As operations I want to split long documents into packages, so that they fit into the language model. Done when the package size can be configured and partial results are merged.
- **L4 Keep settings:** As operations I want to store criteria, anatomy, prompts, legal objections and reports permanently, so that they survive a restart. Done when everything is in a data folder without a database.
- **L5 Provide the application:** As operations I want to run the application with Docker Compose or in a Kubernetes cluster, so that it fits into our environment. Done when images are built on every code change on main, Argo CD can pick them up and the application also runs under a subpath.
- **L6 Trace AI calls:** As operations I want to optionally record AI calls in Langfuse, so that I can evaluate duration and errors. Done when it is switched off without a key and prompts, document texts and answers can be hidden.
- **L7 Control the search in the chat:** As operations I want to set chunk size, overlap, weighting, top x, filters and token limits in a file, so that I can adjust the search without a new image. Done when invalid values are reported and the app starts anyway.

## M. Opportunity file
- **M1 Working basis for the bid:** As bid management I want a page of its own after every evaluation with everything the bid needs, so that the team can start immediately. Done when it is created without further action, can be opened separately and every statement leads to its passage.
- **M2 Keep a worklist:** As bid management I want to give requirements, evidence and bidder questions a status and a note, so that it is clear how far everything is and who is taking care of it. Done when each of the five stages has a percentage, text and colour, the state applies to everyone and a new evaluation deletes no note.
- **M3 Ask in the opportunity file:** As bid management I want to ask questions about the documents there, so that I do not have to search while writing. Done when the chat knows only this one tender.
- **M4 Cover sheet:** As an admin I want to create the fields of the cover sheet myself, so that it suits our approach. Done when every field has a name and a question, is filled with its source after the evaluation, stays empty if nothing is found and entries made by hand are never overwritten.
- **M5 Adjust the worklist:** As an admin I want to change the name and categories of the worklist, including what the AI looks for in each category, so that it suits our approach. Done when everything applies in every opportunity file and can be reset to the default.
- **M6 Work through by category:** As bid management I want to see the worklist by category or as a table, so that I can work through it step by step. Done when every category shows its progress, and I can filter entries by status and move entries to another category.
- **M7 Excel export:** As bid management I want the worklist as an Excel file, so that I can pass it on. Done when it contains category, type, entry, status, note and source of all entries of the selected categories and no text is executed as a formula.
- **M8 Find all tenders:** As bid management I want a menu with all tenders evaluated so far, so that I can open each one again. Done when it is complete even after reloading and entries can be deleted.
- **M9 Select categories:** As bid management I want to add and remove categories for each tender, so that the list shows only what is needed. Done when the default categories are preselected, the selection applies to everyone, removal can be undone and edited entries of a removed category stay visible.
- **M10 Documents and passages concerned:** As bid management I want to see for each category which documents and passages need checking and what needs to be clarified, so that nothing is overlooked. Done when every passage leads to its source, the description can be changed and a new run overwrites no change made by hand.
- **M11 Custom rows:** As bid management I want to enter partners, references, people and tasks myself, so that everything is in one place. Done when every row has a status and note, can be changed and deleted and a new evaluation does not delete it.
- **M12 Keep a risk register:** As bid management I want to enter risks for every tender, so that they accompany the bid. Done when entries can be created, changed and deleted, the state applies to everyone and a new evaluation deletes none of it.
- **M13 Template of the risk register:** As an admin I want to define the fields of a risk including type and dropdown values, so that the register suits our approach. Done when the template applies in every opportunity file, can be reset to the default and existing entries survive a change.


## Deliberately not included
- No sign-in and no separate data per person. The admin view is no access protection. Settings and legal objections apply to all users of the installation.
- No text recognition for scanned PDFs, no old formats (.doc, .xls), no balloon comments from Word.
- The original files are not stored. After reloading the page, opportunity files and stored reports remain; for a new evaluation the documents have to be uploaded again.
