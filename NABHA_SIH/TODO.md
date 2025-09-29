# TODO: Add Full Multilingual Support for UI

## Tasks
- [ ] Create ui_translations.json with all UI strings in English, Hindi, Punjabi.
- [ ] Update routes.py: Load ui translations based on session lang and pass to templates.
- [ ] Update templates/layout.html: Replace hardcoded UI text with translated variables.
- [ ] Update templates/index.html: Replace hardcoded UI text with translated variables.
- [ ] Update templates/teacher_dashboard.html: Replace hardcoded UI text with translated variables.
- [ ] Update templates/section.html: Replace hardcoded UI text with translated variables.
- [ ] Update other templates (login.html, register.html, etc.): Replace hardcoded UI text with translated variables.
- [ ] Test language switching: Ensure UI changes when language is selected.

# Fix Missing Texts in Peer Q&A and Other Tabs

## Tasks
- [x] Add missing keys to ui_translations.json for English, Hindi, Punjabi (e.g., connect_peers, share_learn, etc.).
- [x] Verify JSON syntax and structure.
- [x] Test Peer Q&A pages (/peer_questions, /peer_ask, /peer_chat) to confirm texts appear.

# Fix Missing Texts in Ask Tutor Page

## Tasks
- [x] Add missing keys to ui_translations.json for English, Hindi, Punjabi (e.g., ai_tutor, placeholder, ask_button, tip, ask_another).
- [x] Verify JSON syntax and structure.
- [x] Add "ask_tutor" key to ui_translations.json for nav tab.
- [ ] Test Ask Tutor page (/ask) and navigation tab to confirm texts appear.
