import subprocess
import tempfile
import os
import streamlit as st
import ast
import pandas as pd
import io

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from pyflakes.api import check
from pyflakes.reporter import Reporter
from radon.complexity import cc_visit
from io import StringIO


st.set_page_config(
    page_title="AI Code Review Assistant",
    page_icon="🤖",
    layout="wide"
)


# Dark Blue + Purple Theme

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0b1020, #17132d);
    color: white;
}

[data-testid="stSidebar"] {
    background: #11152b;
}

h1, h2, h3 {
    color: #c4b5fd !important;
}

.stButton > button {
    background: linear-gradient(90deg, #6d28d9, #9333ea);
    color: white;
    border: none;
    border-radius: 10px;
    padding: 10px 20px;
    font-weight: bold;
}

[data-testid="stMetric"] {
    background: #202044;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #7040a8;
}

[data-testid="stTextArea"] textarea {
    background: #171b35;
    color: white;
}
</style>
""", unsafe_allow_html=True)


st.title("🤖 AI Code Review Assistant")
st.caption("Smart Python Code Analysis & Quality Checker")


if "history" not in st.session_state:
    st.session_state.history = []


# Sidebar Navigation

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select Page",
    ["Code Review", "Review History", "Analytics", "About"]
)


# PAGE 1: CODE REVIEW

if page == "Code Review":

    st.header("🔍 Python Code Review")

    uploaded_file = st.file_uploader(
        "Upload Python File",
        type=["py"]
    )

    default_code = ""

    if uploaded_file is not None:
        default_code = uploaded_file.getvalue().decode(
            "utf-8", errors="replace"
        )

    code = st.text_area(
        "Paste your Python Code Here",
        value=default_code,
        height=250
    )

    if st.button("🔍 Analyze Code", type="primary"):

        if not code.strip():

            st.warning("Please enter Python code first.")

        else:

            try:

                # Syntax Checking

                ast.parse(code)

                st.success("✅ Syntax: No syntax errors found!")

                # Code Improvement Suggestions

                st.subheader("💡 Code Improvement Suggestions")

                suggestions = []

                if "print(" in code:
                    suggestions.append(
                        "Use logging instead of print() for debugging."
                    )

                if "except:" in code:
                    suggestions.append(
                        "Use specific exceptions instead of bare except."
                    )

                if "eval(" in code:
                    suggestions.append(
                        "Avoid eval() because it can create security risks."
                    )

                if "TODO" in code:
                    suggestions.append(
                        "Complete pending TODO tasks."
                    )

                if suggestions:

                    for suggestion in suggestions:
                        st.info("💡 " + suggestion)

                else:
                    st.success(
                        "No basic improvement suggestions found."
                    )

                # Pyflakes Analysis

                st.subheader("📝 Code Analysis")

                error_output = StringIO()

                reporter = Reporter(
                    error_output,
                    error_output
                )

                warning_count = check(
                    code,
                    "<user_code>",
                    reporter
                )

                if warning_count == 0:

                    st.success("No Pyflakes warnings found!")

                else:

                    st.warning(
                        f"Found {warning_count} code issue(s)."
                    )

                    st.code(error_output.getvalue())

                # Complexity Analysis

                complexity = cc_visit(code)

                avg_complexity = (
                    sum(item.complexity for item in complexity)
                    / len(complexity)
                    if complexity else 1
                )

                lines = len(code.splitlines())
                functions = code.count("def ")
                classes = code.count("class ")

                score = max(
                    0,
                    100 - warning_count * 5
                    - max(0, avg_complexity - 5) * 2
                )

                st.subheader("📊 Code Quality Score")

                st.metric(
                    "Quality Score",
                    f"{score:.0f}/100"
                )

                col1, col2, col3 = st.columns(3)

                col1.metric("Lines of Code", lines)
                col2.metric("Functions", functions)
                col3.metric("Classes", classes)

                # Security Analysis

                st.subheader("🔐 Security Analysis")

                with tempfile.NamedTemporaryFile(
                    mode="w",
                    suffix=".py",
                    delete=False,
                    encoding="utf-8"
                ) as temp_file:

                    temp_file.write(code)
                    temp_path = temp_file.name

                try:

                    result = subprocess.run(
                        ["bandit", "-f", "txt", temp_path],
                        capture_output=True,
                        text=True,
                        timeout=30
                    )

                    if result.returncode in [0, 1]:

                        if "No issues identified" in result.stdout:

                            st.success(
                                "No security issues detected!"
                            )

                        else:

                            st.warning(
                                "Security analysis completed."
                            )

                            st.code(
                                result.stdout or "No security warnings."
                            )

                    else:

                        st.error(
                            "Bandit analysis could not be completed."
                        )

                        st.code(result.stderr)

                except FileNotFoundError:

                    st.error(
                        "Bandit is not installed. Run: pip install bandit"
                    )

                finally:

                    if os.path.exists(temp_path):
                        os.remove(temp_path)

                # Complexity Result

                st.subheader("⚙️ Code Complexity")

                st.write(
                    f"Average Complexity: {avg_complexity:.2f}"
                )

                # Save Review History

                st.session_state.history.append({
                    "Lines": lines,
                    "Functions": functions,
                    "Classes": classes,
                    "Warnings": warning_count,
                    "Score": round(score)
                })

                st.success("Code Review Completed Successfully!")

            except SyntaxError as e:

                st.error(f"Syntax Error: {e}")

            except Exception as e:

                st.error(f"Analysis Error: {e}")


# PAGE 2: REVIEW HISTORY

elif page == "Review History":

    st.header("📚 Code Review History")

    if st.session_state.history:

        df = pd.DataFrame(st.session_state.history)

        st.dataframe(
            df,
            use_container_width=True
        )

        # CSV Download

        csv = df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="📥 Download CSV Report",
            data=csv,
            file_name="code_review_report.csv",
            mime="text/csv"
        )

        # PDF Download

        pdf_buffer = io.BytesIO()

        pdf = canvas.Canvas(
            pdf_buffer,
            pagesize=letter
        )

        pdf.setFont("Helvetica-Bold", 18)

        pdf.drawString(
            50, 750,
            "AI Code Review Report"
        )

        pdf.setFont("Helvetica", 11)

        y = 710

        for index, row in df.iterrows():

            if y < 60:
                pdf.showPage()
                y = 750

            pdf.drawString(
                50,
                y,
                f"Review {index + 1}: Score = {row['Score']}, Warnings = {row['Warnings']}"
            )

            y -= 25

        pdf.save()

        pdf_buffer.seek(0)

        st.download_button(
            label="📄 Download PDF Report",
            data=pdf_buffer,
            file_name="code_review_report.pdf",
            mime="application/pdf"
        )

        if st.button("🗑️ Clear History"):

            st.session_state.history = []

            st.rerun()

    else:

        st.info(
            "No review history available. Analyze some code first."
        )


# PAGE 3: ANALYTICS

elif page == "Analytics":

    st.header("📊 Analytics Dashboard")

    if st.session_state.history:

        df = pd.DataFrame(st.session_state.history)

        total_reviews = len(df)

        avg_score = df["Score"].mean()

        total_warnings = df["Warnings"].sum()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Reviews",
            total_reviews
        )

        col2.metric(
            "Average Quality Score",
            f"{avg_score:.1f}/100"
        )

        col3.metric(
            "Total Warnings",
            int(total_warnings)
        )

        st.subheader("📈 Quality Score Trend")

        st.line_chart(df["Score"])

        st.subheader("⚠️ Code Warnings")

        st.bar_chart(df["Warnings"])

        st.subheader("📋 Review Records")

        st.dataframe(
            df,
            use_container_width=True
        )

    else:

        st.info(
            "Please analyze Python code first to view analytics."
        )


# PAGE 4: ABOUT

elif page == "About":

    st.header("ℹ️ About This Project")

    st.write("""
    AI Code Review Assistant is a Python code analysis tool.

    Features:

    - Python Syntax Checking
    - Pyflakes Code Analysis
    - Code Quality Score
    - Complexity Analysis
    - Security Analysis
    - Code Improvement Suggestions
    - Review History
    - CSV Report Download
    - PDF Report Download
    - Analytics Dashboard

    Technologies Used:

    Python, Streamlit, Pandas, Pyflakes,
    Radon, Bandit and ReportLab.
    """)

    st.info(
        "This project helps developers analyze and improve Python code."
    )