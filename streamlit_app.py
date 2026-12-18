"""진입점: 페이지 고르기만 한다 (C20, D-042). 각 페이지는 views/*.py.

로컬: `streamlit run streamlit_app.py`. 배포: app.py(st.App ASGI)가 이 파일을 띄운다.
"""
import streamlit as st

from src.ui_common import CSS

st.set_page_config(page_title="로봇 의료기기 안전정보", page_icon="🦾", layout="wide")
st.html(CSS)

page = st.Page  # 주소(url_path)는 바꾸지 않는다: 공유 링크·공개 URL 점검이 쓴다
PAGES = {  # C48 (D-079): 상단 메뉴 10개 → 홈 + 묶음 3개(드롭다운)
    "": [page("views/home.py", title="홈", icon=":material/home:", url_path="home", default=True)],
    "조회": [
        page("views/status.py", title="현황", icon=":material/bar_chart:", url_path="status"),
        page("views/explore.py", title="보고 탐색", icon=":material/search:", url_path="explore"),
        page("views/recalls.py", title="리콜", icon=":material/assignment_return:", url_path="recalls"),
        page("views/ortho.py", title="정형·신경 로봇", icon=":material/precision_manufacturing:", url_path="ortho"),
    ],
    "검토": [
        page("views/structure.py", title="기기 구조", icon=":material/view_in_ar:", url_path="structure"),
        page("views/compare.py", title="도입 검토 비교", icon=":material/compare:", url_path="compare"),
        page("views/appendix.py", title="근거 부록", icon=":material/file_download:", url_path="appendix"),
    ],
    "참고": [
        page("views/kr_holdings.py", title="국내 보유 현황", icon=":material/local_hospital:", url_path="kr-holdings"),
        page("views/guide.py", title="읽는 법·용어집", icon=":material/menu_book:", url_path="guide"),
    ],
}
st.navigation(PAGES, position="top").run()
