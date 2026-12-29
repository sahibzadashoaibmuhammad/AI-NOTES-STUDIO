# Manual Testing Checklist

## Automated checks
Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Manual application checks
- [ ] Create an account with valid details.
- [ ] Reject duplicate email and passwords shorter than 8 characters.
- [ ] Log in with correct password; reject incorrect password.
- [ ] Log out and confirm the protected workspace is not visible.
- [ ] Log in as a second test user and verify the first user's history is not shown.
- [ ] Upload a text-based PDF.
- [ ] Upload a DOCX with paragraphs and a table.
- [ ] Upload a UTF-8 TXT file.
- [ ] Reject unsupported and empty documents with a clear message.
- [ ] Generate short, medium and detailed summaries.
- [ ] Confirm whether the output backend is DistilBART or the labelled extractive fallback.
- [ ] Generate key points, simple explanation, topics and keywords.
- [ ] Ask a question answered in the notes and one not answered in the notes.
- [ ] Generate MCQs and flashcards; manually check correctness and count.
- [ ] Test Urdu translation when the MarianMT model is available.
- [ ] Export TXT, PDF and DOCX.
- [ ] Save summary, refresh app, verify history persists.
- [ ] Test a long document and record processing time/memory use.

Do not mark a manual item complete until it has been run on the target computer. Record screenshots for the report/presentation where required.
