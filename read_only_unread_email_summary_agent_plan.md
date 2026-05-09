# Read-Only Unread Email Summary Agent — Project Plan

## 1. Project Goal

Build a minimal local agent that summarizes unread emails and writes the result to a Markdown file.

The system must:

- Read unread emails from a configured mailbox.
- Summarize each unread email using a local llama.cpp-compatible Qwen3 4B model.
- Generate a single Markdown summary document.
- Save the Markdown file to a configured local output folder.
- Enforce strict read-only behavior for email access.
- Avoid any email modification, deletion, sending, archiving, labeling, or mark-as-read behavior.

This project is intentionally designed as a small, simple, non-extensible MVP.

---

## 2. Non-Goals

Do not implement the following:

- Web UI
- Desktop UI
- Database
- Vector database
- RAG
- Long-term memory
- Multi-account support
- Attachment parsing
- Calendar integration
- Contact integration
- Email reply generation
- Email sending
- Draft creation
- Mark-as-read
- Delete / archive / move / label operations
- Complex agent framework such as LangChain, AutoGen, CrewAI, etc.
- Tool-calling LLM agent behavior
- External LLM API calls

The LLM must only receive text and return summaries. It must not control tools or permissions.

---

## 3. High-Level Architecture

```text
┌────────────────────┐
│ CLI Entry Point     │
│ run.py              │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ Config Loader       │
│ config.yaml         │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ Mail Reader         │
│ Read-only IMAP      │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ Mail Normalizer     │
│ Clean email text    │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ Summarizer          │
│ Local Qwen3 4B      │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ Markdown Builder    │
│ Build .md content   │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐
│ File Writer         │
│ Save to output dir  │
└────────────────────┘
```

---

## 4. Recommended Tech Stack

Use Python.

Recommended libraries:

- `imaplib` for IMAP access
- `email` from Python standard library for MIME parsing
- `beautifulsoup4` or `html2text` for HTML-to-text conversion
- `requests` for calling the local llama.cpp-compatible API
- `PyYAML` for config loading
- `pathlib` for safe file path handling
- `datetime` for timestamped output files

Do not use an agent framework.

---

## 5. Directory Structure

```text
email_summary_agent/
│
├── config.yaml
├── run.py
│
├── src/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── mail_reader.py
│   ├── mail_normalizer.py
│   ├── summarizer.py
│   ├── markdown_builder.py
│   ├── file_writer.py
│   └── models.py
│
├── tests/
│   ├── test_mail_normalizer.py
│   ├── test_markdown_builder.py
│   ├── test_file_writer.py
│   └── test_permissions.py
│
└── outputs/
```

---

## 6. Configuration Design

Create `config.yaml`.

Example:

```yaml
email:
  imap_host: "imap.gmail.com"
  imap_port: 993
  username: "your_email@gmail.com"
  password_env_var: "EMAIL_APP_PASSWORD"
  mailbox: "INBOX"
  max_unread: 30

llm:
  endpoint: "http://localhost:8080/v1/chat/completions"
  model: "qwen3-4b"
  temperature: 0.2
  max_tokens: 600
  timeout_seconds: 120

summary:
  language: "Chinese"
  max_email_chars: 8000

output:
  folder: "D:/EmailSummaries"
  filename_prefix: "unread_email_summary"
```

Important:

- Do not store the email password directly in `config.yaml`.
- Load the password from an environment variable.
- If the password environment variable is missing, fail immediately.
- If the output folder does not exist, fail immediately.
- Do not auto-create arbitrary folders in MVP.

---

## 7. Data Models

Create `src/models.py`.

Recommended dataclasses:

```python
@dataclass(frozen=True)
class RawEmail:
    uid: str
    subject: str
    sender: str
    date: str
    plain_body: str | None
    html_body: str | None
    attachment_names: list[str]


@dataclass(frozen=True)
class NormalizedEmail:
    uid: str
    subject: str
    sender: str
    date: str
    body_text: str
    attachment_names: list[str]
    was_truncated: bool


@dataclass(frozen=True)
class EmailSummary:
    uid: str
    subject: str
    sender: str
    date: str
    summary: str
    importance: str
    action_items: list[str]
    category: str
    was_truncated: bool
```

Allowed `importance` values:

```text
high
normal
low
unknown
```

Allowed `category` values:

```text
important
normal
notification
marketing
unknown
```

---

## 8. Module Responsibilities

### 8.1 `config_loader.py`

Responsibilities:

- Load `config.yaml`.
- Validate required fields.
- Load email password from environment variable.
- Validate that output folder exists.
- Validate that LLM endpoint is configured.

Must not:

- Create files.
- Connect to email.
- Call LLM.

---

### 8.2 `mail_reader.py`

Responsibilities:

- Connect to IMAP server via SSL.
- Authenticate.
- Open mailbox in read-only mode.
- Search unread emails.
- Fetch email headers and body.
- Return a list of `RawEmail`.

Read-only requirements:

- Use read-only mailbox access.
- Prefer `EXAMINE` semantics or `imaplib.select(mailbox, readonly=True)`.
- Only use safe IMAP commands:
  - `LOGIN` / authentication
  - `SELECT readonly=True` or equivalent
  - `SEARCH`
  - `FETCH`
  - `LOGOUT`

Forbidden behavior:

- Do not call `STORE`.
- Do not call `EXPUNGE`.
- Do not call `COPY`.
- Do not call `MOVE`.
- Do not call `APPEND`.
- Do not call delete logic.
- Do not mark messages as read.
- Do not send emails.
- Do not create drafts.
- Do not modify labels or folders.

Implementation note:

The email reader should expose only one public method:

```python
def fetch_unread_emails(config) -> list[RawEmail]:
    ...
```

Do not create public methods for delete, move, archive, mark-as-read, send, or reply.

---

### 8.3 `mail_normalizer.py`

Responsibilities:

- Convert `RawEmail` to `NormalizedEmail`.
- Prefer `plain_body` if available.
- If only HTML body exists, convert HTML to plain text.
- Normalize whitespace.
- Remove excessive empty lines.
- Truncate long emails to `summary.max_email_chars`.
- Preserve attachment names but do not open or parse attachments.

Rules:

- Do not access links.
- Do not download remote images.
- Do not open attachments.
- Do not infer information from filenames beyond listing them.

---

### 8.4 `summarizer.py`

Responsibilities:

- Call local LLM endpoint.
- Send one normalized email at a time.
- Return structured summary data.
- Handle LLM timeout and errors gracefully.

The LLM endpoint should be OpenAI-compatible:

```text
POST /v1/chat/completions
```

Request style:

```json
{
  "model": "qwen3-4b",
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "..."}
  ],
  "temperature": 0.2,
  "max_tokens": 600
}
```

System prompt:

```text
You are a read-only email summarization assistant.
You only summarize the provided email content.
You must not invent information.
You must not suggest sending, deleting, archiving, moving, labeling, or marking emails as read.
If no action item is explicitly present, write "无明确行动项".
Output must be concise Chinese.
```

User prompt template:

```text
请总结下面这封未读邮件。

要求：
1. 使用中文。
2. 不要编造邮件中没有的信息。
3. 提取核心内容。
4. 提取明确行动项。
5. 判断重要程度：high / normal / low / unknown。
6. 判断分类：important / normal / notification / marketing / unknown。
7. 如果没有明确行动项，写“无明确行动项”。

邮件元数据：
Subject: {subject}
From: {sender}
Date: {date}
Attachments: {attachment_names}
Was Truncated: {was_truncated}

邮件正文：
{body_text}

请按以下 JSON 格式输出，不要输出额外解释：

{
  "summary": "...",
  "importance": "normal",
  "category": "normal",
  "action_items": ["..."]
}
```

The implementation should parse this JSON. If parsing fails:

- Keep the raw LLM response as `summary`.
- Set `importance = "unknown"`.
- Set `category = "unknown"`.
- Set `action_items = ["解析失败，请人工查看"]`.

---

### 8.5 `markdown_builder.py`

Responsibilities:

- Convert `list[EmailSummary]` into one Markdown document.
- Group emails by category or importance.
- Include generation timestamp.
- Include total unread count processed.
- Include warning if any emails were truncated.
- Include clear action items.

Recommended Markdown structure:

```markdown
# 未读邮件总结

生成时间：YYYY-MM-DD HH:mm:ss

处理邮件数量：N

> 本文档由本地只读邮件总结工具生成。工具不会修改、删除、归档、标记或发送任何邮件。

---

## 高优先级邮件

### 1. Subject

- 发件人：
- 时间：
- 分类：
- 重要程度：
- 摘要：
- 行动项：
  - ...
- 附件：
  - ...

---

## 普通邮件

...

---

## 通知 / 营销 / 可能无需处理

...
```

---

### 8.6 `file_writer.py`

Responsibilities:

- Write Markdown content to the configured output folder.
- Generate timestamped filename.
- Prevent path traversal.
- Prevent overwriting existing files.

Filename format:

```text
unread_email_summary_YYYY-MM-DD_HHMMSS.md
```

Rules:

- Only write `.md` files.
- Only write inside configured output folder.
- If a file with the same name exists, append a numeric suffix.
- Do not read arbitrary local files.
- Do not write outside the output folder.
- Do not create system-level folders.

---

### 8.7 `run.py`

Responsibilities:

- Load config.
- Fetch unread emails.
- Normalize emails.
- Summarize each email.
- Build Markdown.
- Save Markdown.
- Print final output path.

Recommended flow:

```python
def main():
    config = load_config("config.yaml")
    raw_emails = fetch_unread_emails(config)
    normalized = [normalize_email(e, config) for e in raw_emails]
    summaries = [summarize_email(e, config) for e in normalized]
    markdown = build_markdown(summaries)
    output_path = write_markdown(markdown, config)
    print(f"Summary written to: {output_path}")
```

---

## 9. Permission Boundary Design

The project must enforce security through absence of capability.

### 9.1 Email Capability Boundary

The email module must not contain functions for:

- `delete_email`
- `archive_email`
- `move_email`
- `send_email`
- `reply_email`
- `forward_email`
- `mark_as_read`
- `create_draft`
- `apply_label`

The only email-facing operation should be:

```python
fetch_unread_emails()
```

### 9.2 LLM Capability Boundary

The LLM must not call tools.

The program calls the LLM as a pure text summarization function:

```text
NormalizedEmail -> EmailSummary
```

The LLM should not receive credentials, config values, file paths, or environment variables.

### 9.3 File Capability Boundary

The file writer may only write Markdown output to the configured output folder.

It must not:

- Read arbitrary files.
- Write outside the configured folder.
- Overwrite existing files.
- Execute scripts.
- Create non-Markdown files.

---

## 10. Error Handling Requirements

### 10.1 Email Connection Errors

If IMAP login fails:

- Print a clear error.
- Do not retry infinitely.
- Do not create an output file unless at least one email was processed.

### 10.2 No Unread Emails

If no unread emails exist:

Generate a Markdown file with:

```markdown
# 未读邮件总结

生成时间：...

处理邮件数量：0

当前没有未读邮件。
```

### 10.3 LLM Failure

If LLM call fails for one email:

- Do not stop the whole run.
- Include that email in Markdown.
- Mark summary as failed.

Example:

```markdown
- 摘要：LLM 总结失败，请人工查看原邮件。
- 行动项：请人工查看
```

### 10.4 Partial Failure

If some emails succeed and some fail:

- Still generate Markdown.
- Include a failure count at the top.

---

## 11. Testing Plan

### 11.1 Unit Tests

Create tests for:

#### `test_mail_normalizer.py`

- Plain text email normalization.
- HTML-only email conversion.
- Long email truncation.
- Attachment filename preservation.
- Excessive whitespace cleanup.

#### `test_markdown_builder.py`

- Empty email list.
- One normal summary.
- Multiple summaries grouped by importance.
- Failed summary rendering.
- Truncated email warning rendering.

#### `test_file_writer.py`

- Writes `.md` file to configured folder.
- Rejects path traversal.
- Does not overwrite existing file.
- Rejects non-Markdown filename.
- Fails if output folder does not exist.

#### `test_permissions.py`

- Ensure no forbidden public email methods exist.
- Ensure mail reader source does not call forbidden IMAP commands.
- Ensure no SMTP library is imported.
- Ensure no send/reply/delete/archive functions exist.

Forbidden keywords to check:

```text
SMTP
smtplib
store
expunge
delete
archive
move
copy
append
sendmail
mark_as_read
create_draft
reply
forward
```

The test should be pragmatic and not over-engineered, but it should catch obvious violations.

---

## 12. Manual Acceptance Criteria

The implementation is complete when:

1. Running `python run.py` reads unread emails from the configured mailbox.
2. The mailbox is opened in read-only mode.
3. No email is marked as read after the run.
4. No email is moved, deleted, archived, labeled, replied to, or sent.
5. A Markdown file is generated in the configured output folder.
6. The Markdown file contains:
   - Generation timestamp
   - Number of processed unread emails
   - Sender
   - Subject
   - Date
   - Summary
   - Importance
   - Category
   - Action items
   - Attachment names, if present
7. If no unread emails exist, a valid Markdown file is still generated.
8. If one LLM call fails, the run continues.
9. The program does not call external LLM APIs.
10. The LLM endpoint is local and configurable.

---

## 13. Suggested Implementation Order for Codex

Implement in this order:

1. Create project structure.
2. Create `models.py`.
3. Create `config_loader.py`.
4. Create `mail_normalizer.py`.
5. Create `markdown_builder.py`.
6. Create `file_writer.py`.
7. Create `summarizer.py`.
8. Create `mail_reader.py`.
9. Create `run.py`.
10. Add tests.
11. Run tests.
12. Do a manual read-only mailbox test.

Do not start with the IMAP module. Start with pure functions first.

---

## 14. Codex Guardrails

Codex must not add features beyond this plan.

Specifically, do not add:

- Email sending
- Email replying
- Draft creation
- Email deletion
- Email archiving
- Email moving
- Mark-as-read behavior
- Web UI
- Database
- RAG
- Vector store
- External LLM provider
- Attachment parsing
- Multi-user support
- OAuth flow
- Background daemon

If a missing requirement is discovered, prefer failing safely instead of adding broad capabilities.

---

## 15. Expected MVP Behavior

Example terminal run:

```text
$ python run.py

Loaded config.
Connected to IMAP mailbox in read-only mode.
Found 8 unread emails.
Summarized 8 emails.
Wrote Markdown summary to:
D:/EmailSummaries/unread_email_summary_2026-05-08_103000.md
```

Example output file:

```text
D:/EmailSummaries/unread_email_summary_2026-05-08_103000.md
```

---

## 16. Final Architecture Decision

This should not be implemented as a general-purpose autonomous agent.

It should be implemented as a deterministic local pipeline:

```text
Read unread emails -> Normalize text -> Summarize with local LLM -> Generate Markdown -> Save file
```

The LLM is not the permission holder.  
The Python program is the permission holder.  
The Python program should expose only the minimum permissions needed to complete the task.

The safest design is:

```text
No write email functions exist.
No send email functions exist.
No delete email functions exist.
No mark-as-read functions exist.
```

Security should come from missing capabilities, not from trusting the model to behave.
