"""진입점: 페이지 고르기만 한다 (C20, D-042). 각 페이지는 views/*.py.

로컬: `streamlit run streamlit_app.py`. 배포: app.py(st.App ASGI)가 이 파일을 띄운다.
"""
import streamlit as st

from src.ui_common import CSS

st.set_page_config(page_title="로봇 의료기기 안전정보", page_icon="🦾", layout="wide")
st.html(CSS)

PAGES = [
    st.Page("views/home.py", title="홈", icon=":material/home:", url_path="home", default=True),
    st.Page("views/status.py", title="현황", icon=":material/bar_chart:", url_path="status"),
    st.Page("views/explore.py", title="보고 탐색", icon=":material/search:", url_path="explore"),
    st.Page("views/recalls.py", title="리콜", icon=":material/assignment_return:", url_path="recalls"),
    st.Page("views/structure.py", title="기기 구조", icon=":material/view_in_ar:", url_path="structure"),
    st.Page("views/compare.py", title="도입 검토 비교", icon=":material/compare:", url_path="compare"),
    st.Page("views/ortho.py", title="정형·신경 로봇", icon=":material/precision_manufacturing:", url_path="ortho"),
    st.Page("views/appendix.py", title="근거 부록", icon=":material/file_download:", url_path="appendix"),
    st.Page("views/kr_holdings.py", title="국내 보유 현황", icon=":material/local_hospital:", url_path="kr-holdings"),
    st.Page("views/guide.py", title="읽는 법·용어집", icon=":material/menu_book:", url_path="guide"),
]
st.navigation(PAGES, position="top").run()
