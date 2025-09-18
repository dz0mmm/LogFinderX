# app.py
# Najprostsza przeglądarkowa wyszukiwarka logów (.log/.txt)

import re
import streamlit as st

st.set_page_config(page_title="LogFinderX", page_icon="🪵", layout="wide")
st.title("🪵 LogFinderX")
st.caption("Upload the .log/.txt file, enter the words (or regex) and see the lines with matches. © 2025 by Daniel Zommer")

# 1) Wgrywanie pliku
uploaded = st.file_uploader("Upload log file (.txt / .log)", type=["txt", "log"])

# 2) Słowa kluczowe
kw_input = st.text_input("Words/phrases (separate by commas)", "error, warning, exception")

# 3) Ustawienia
col1, col2, col3 = st.columns(3)
with col1:
    ignore_case = st.checkbox("Ignore case", value=True)
with col2:
    whole_word = st.checkbox("Only whole words", value=False)
with col3:
    use_regex = st.checkbox("Use as regex", value=False)

context = st.number_input("Context (±N lines)", min_value=0, max_value=10, value=0, step=1)

st.divider()

# Mały pomocnik: kompilacja wzorców
def compile_patterns(raw_keywords, ignore_case, whole_word, use_regex):
    flags = re.IGNORECASE if ignore_case else 0
    patterns = []
    for raw in raw_keywords:
        kw = raw.strip()
        if not kw:
            continue
        if use_regex:
            pat = kw if not whole_word else rf"\b(?:{kw})\b"
        else:
            base = re.escape(kw)
            pat = rf"\b{base}\b" if whole_word else base
        try:
            patterns.append((kw, re.compile(pat, flags)))
        except re.error as e:
            st.warning(f"❗ Incorrect regex for „{kw}”: {e}")
    return patterns

# Podświetlanie trafień (HTML <mark>)
def highlight_all(text, pattern: re.Pattern):
    return pattern.sub(lambda m: f"<mark>{m.group(0)}</mark>", text)

# Główna akcja po kliknięciu
if st.button("🔎 Search in file", disabled=(uploaded is None)):
    if uploaded is None:
        st.info("First, upload the file.")
    else:
        content = uploaded.read().decode("utf-8", errors="ignore")
        lines = content.splitlines()
        keywords = [k for k in (kw_input.split(","))]

        patterns = compile_patterns(keywords, ignore_case, whole_word, use_regex)

        total_hits = 0
        results_csv_rows = ["line_no,keyword,line"]

        st.subheader("Results")
        for i, line in enumerate(lines):
            matched = None
            for (name, pat) in patterns:
                if pat.search(line):
                    matched = (name, pat)
                    break
            if matched:
                total_hits += 1
                name, pat = matched

                # Kontekst
                start = max(0, i - context)
                end = min(len(lines), i + context + 1)
                before = lines[start:i]
                after = lines[i+1:end]

                # HTML z podświetleniem
                html_line = highlight_all(line, pat)

                with st.expander(f"[{i+1}] {name}"):
                    st.markdown(html_line, unsafe_allow_html=True)
                    if context > 0:
                        if before:
                            st.code("\n".join(before), language="text")
                        if after:
                            st.code("\n".join(after), language="text")

                # Do CSV (bez HTML)
                safe_line = line.replace('"', '""')
                results_csv_rows.append(f'{i+1},"{name}","{safe_line}"')

        st.write(f"🔢 Hits: **{total_hits}**")

        # Pobieranie CSV
        if total_hits > 0:
            csv_data = "\n".join(results_csv_rows).encode("utf-8")
            st.download_button("⬇️ Download CSV results", data=csv_data, file_name="log_hits.csv", mime="text/csv")
        else:
            st.info("No matches for the words you entered.")
else:
    st.info("Upload a file, enter the words and click „Search in file”.")
