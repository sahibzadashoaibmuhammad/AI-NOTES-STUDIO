import io
import tempfile
import unittest
from pathlib import Path

import database
from auth import register, login
from export_utils import make_txt, make_pdf, make_docx
from summarizer import (generate_summary, extract_key_points, explain_simply,
                        extract_topics_and_keywords, ask_question_about_notes,
                        generate_mcqs, generate_flashcards)
from utils.document_reader import extract_document

SAMPLE = (
    "Photosynthesis is the process by which green plants make food. "
    "Plants use sunlight, water and carbon dioxide to produce glucose and oxygen. "
    "Chlorophyll absorbs light energy during this process. "
    "The process is important because it stores energy in food and releases oxygen."
)

class CoreTests(unittest.TestCase):
    def test_txt_extraction_and_empty_validation(self):
        text, ocr = extract_document('notes.txt', b'Hello\r\n\r\nworld')
        self.assertEqual(text, 'Hello\n\nworld')
        self.assertFalse(ocr)
        with self.assertRaises(ValueError):
            extract_document('empty.txt', b'   ')

    def test_docx_extraction(self):
        from docx import Document
        doc = Document(); doc.add_paragraph('Operating systems manage computer resources.')
        doc.add_table(rows=1, cols=1).cell(0, 0).text = 'Memory management'
        stream = io.BytesIO(); doc.save(stream)
        text, _ = extract_document('notes.docx', stream.getvalue())
        self.assertIn('Operating systems', text)
        self.assertIn('Memory management', text)

    def test_pdf_extraction(self):
        from reportlab.pdfgen import canvas
        stream = io.BytesIO(); c = canvas.Canvas(stream)
        c.drawString(72, 760, 'A computer network connects devices to share information.')
        c.save()
        text, _ = extract_document('notes.pdf', stream.getvalue())
        self.assertIn('computer network', text)

    def test_unsupported_file(self):
        with self.assertRaises(ValueError):
            extract_document('notes.exe', b'not supported')

    def test_model_import_failure_uses_fallback(self):
        from summarizer import load_summary_model
        tokenizer, model = load_summary_model()
        if tokenizer is None or model is None:
            self.assertTrue(generate_summary(SAMPLE, 'Short'))

    def test_long_document_chunking_and_summary(self):
        long_text = ' '.join([SAMPLE] * 80)
        summary = generate_summary(long_text, 'Detailed')
        self.assertTrue(summary)
        self.assertLess(len(summary.split()), len(long_text.split()))

    def test_invalid_summary_length(self):
        with self.assertRaises(ValueError):
            generate_summary(SAMPLE, 'Extra Long')

    def test_extractive_study_features(self):
        summary = generate_summary(SAMPLE, 'Short')
        self.assertTrue(summary)
        self.assertIn('Photosynthesis', summary)
        self.assertIn('1.', extract_key_points(SAMPLE))
        self.assertIn('simple words', explain_simply(SAMPLE).lower())
        topics, keywords = extract_topics_and_keywords(SAMPLE)
        self.assertTrue(topics)
        self.assertTrue(keywords)
        answer = ask_question_about_notes('What does photosynthesis produce?', SAMPLE)
        self.assertIn('glucose', answer.lower())
        self.assertIn('Q1.', generate_mcqs(SAMPLE, number_of_questions=1))
        self.assertIn('Card 1', generate_flashcards(SAMPLE, number_of_cards=1))

    def test_exports(self):
        sections = [('Summary', 'This is a summary.'), ('Key points', '- First point')]
        self.assertIn(b'This is a summary', make_txt('Study pack', sections))
        self.assertTrue(make_pdf('Study pack', sections).startswith(b'%PDF'))
        self.assertTrue(make_docx('Study pack', sections).startswith(b'PK'))

    def test_password_auth_and_user_scoped_history(self):
        old_path = database.DB_PATH
        with tempfile.TemporaryDirectory() as tmp:
            database.DB_PATH = Path(tmp) / 'test.db'
            try:
                database.init_db()
                ok, _ = register('Test User', 'test@example.com', 'securepass123')
                self.assertTrue(ok)
                self.assertIsNotNone(login('test@example.com', 'securepass123'))
                self.assertIsNone(login('test@example.com', 'wrong-password'))
                first = login('test@example.com', 'securepass123')
                second_ok, _ = register('Other User', 'other@example.com', 'securepass123')
                self.assertTrue(second_ok)
                second = login('other@example.com', 'securepass123')
                database.save_summary(first['id'], 'one.txt', 10, 'Short', 'private summary', 'private source')
                self.assertEqual(len(database.list_summaries(first['id'])), 1)
                self.assertEqual(len(database.list_summaries(second['id'])), 0)
            finally:
                database.DB_PATH = old_path

if __name__ == '__main__':
    unittest.main()
