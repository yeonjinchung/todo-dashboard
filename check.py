#!/usr/bin/env python3
"""todo-dashboard/index.html 정적 점검.
- 코드(비밀번호) 평문·개인 할 일 본문이 HTML에 남아 있지 않은지
- 필요한 요소와 연동 설정이 들어 있는지
- 태그 짝이 대략 맞는지
"""
import re
import sys
from html.parser import HTMLParser

PATH = "index.html"
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}

fails = []
warns = []


def fail(msg):
    fails.append(msg)


def warn(msg):
    warns.append(msg)


html = open(PATH, encoding="utf-8").read()

# 1) 비밀 코드 평문 금지 — 네 자리 코드가 어디에도 없어야 한다
for bad in ["2603"]:
    if bad in html:
        fail("코드 평문이 HTML에 들어 있음: " + bad)

# 2) 개인 할 일·비서실 카드 본문이 HTML에 없어야 한다 (서버 시드에만 존재)
for bad in ["아르코", "용천초", "계명대", "포항문화재단", "예술경영지원센터",
            "Anthropic", "샤론", "감각의 경계", "루지움",
            "로건", "지민", "연진", "후쿠오카", "서울우유", "롯데스위트파크",
            "커비", "스시다케타", "쩡판즈", "케이옥션", "수성문화재단",
            "대구문화예술진흥원", "홍익대", "영남대", "경북대", "교대부초", "기장"]:
    if bad in html:
        fail("개인 데이터가 HTML에 들어 있음: " + bad)

# 3) DB 비밀번호·서비스 키가 없어야 한다
for bad in ["HZu5cCPlYz262VnAMI8yN4As", "service_role"]:
    if bad in html:
        fail("노출되면 안 되는 값이 들어 있음: " + bad)

# 4) 연동 설정
must = [
    "https://bbpbihsfvhtpzmpedquo.supabase.co",
    "sb_publishable_qPGbg_lPx-qUAtKDVFp9lw_PFu2zn6P",
    "'todo-dashboard-v1:'",
    "dashboard_rooms",
    "postgres_changes",
    "@supabase/supabase-js@2",
]
for m in must:
    if m not in html:
        fail("빠진 연동 설정: " + m)

# 5) 가족 대시보드 자산을 건드리지 않는지
for bad in ["family-dashboard-v1:", "로건이네", "family-dashboard/"]:
    if bad in html:
        fail("가족 대시보드와 섞인 흔적: " + bad)

# 6) 필수 요소
ids = [
    "gate", "gatePin", "gateBtn", "gateMsg",
    "todayLine", "progressTxt", "progressBar", "syncPill",
    "addForm", "addText", "addDue", "addDueField", "addDueClear", "addPri",
    "filters", "sortSel", "list", "empty", "toast", "toastBtn", "changeCode",
    "brand", "todoSection", "officeSection", "officeTotal",
    "officeArt", "officeStatus", "officeUpdated", "officeChips", "officeSections",
    "officeEmpty", "statMonitor", "statDue", "statBooking", "statCheck",
]
found_ids = set(re.findall(r'id="([^"]+)"', html))
for i in ids:
    if i not in found_ids:
        fail("요소 id 없음: " + i)

for f in ["all", "active", "done"]:
    if 'data-filter="%s"' % f not in html:
        fail("필터 버튼 없음: " + f)
for p in ["high", "mid", "low"]:
    if 'data-pri="%s"' % p not in html:
        fail("중요도 버튼 없음: " + p)
for s in ["due", "pri", "new"]:
    if 'value="%s"' % s not in html:
        fail("정렬 옵션 없음: " + s)

# 7-1) 탭 전환 UI가 남아 있지 않은지 (한 화면 통합)
for bad in ['id="tabs"', 'id="tabTodo"', 'id="tabOffice"', 'id="viewTodo"',
            'id="viewOffice"', 'role="tablist"', 'role="tab"']:
    if bad in html:
        fail("탭 UI가 남아 있음: " + bad)

# 7-2) 스크립트가 참조하는 요소 id가 HTML에 모두 있는지 (오타·누락 조기 발견)
for used in sorted(set(re.findall(r"el\('#([A-Za-z0-9_-]+)'\)", html))):
    if used not in found_ids:
        fail("스크립트가 찾는 id가 HTML에 없음: " + used)

# 7) 인라인 이벤트 핸들러 금지
if re.search(r'\son(click|change|input|submit|load)\s*=', html):
    fail("인라인 이벤트 핸들러가 있음")

# 8) 스크립트 1개(인라인) 존재
scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.S)
if len(scripts) != 2:
    fail("스크립트 블록 수가 2가 아님: %d" % len(scripts))

# 9) 태그 짝
class Checker(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.problems = []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack:
            self.problems.append("닫는 태그만 있음: " + tag)
            return
        if self.stack[-1] == tag:
            self.stack.pop()
            return
        if tag in self.stack:
            while self.stack and self.stack[-1] != tag:
                self.problems.append("닫히지 않은 태그: " + self.stack.pop())
            if self.stack:
                self.stack.pop()
        else:
            self.problems.append("짝 없는 닫는 태그: " + tag)


c = Checker()
c.feed(html)
for p in c.problems:
    fail(p)
for left in c.stack:
    fail("끝까지 닫히지 않은 태그: " + left)

# 10) 용량 (한 파일로 뜨는지)
size = len(html.encode("utf-8"))
if size > 200 * 1024:
    warn("파일이 200KB를 넘음: %d bytes" % size)

# 12) 완료 후 2일(48시간) 자동 삭제 로직
for m in ["completedAt", "DONE_TTL_MS", "2 * 24 * 60 * 60 * 1000", "pruneExpired",
          "sweepExpired", "SWEEP_EVERY_MS"]:
    if m not in html:
        fail("완료 2일 자동 삭제 로직 없음: " + m)

# 14) 🎀 뽀의 비서실 (투두와 한 화면)
for m in ["ppo-office.png", "normalizeOffice", "state.office",
          "officeCat", "sendToTodo", "toggleOfficeItem", "뽀의 비서실",
          "뽀가 챙기고 있는 일", "내 투두"]:
    if m not in html:
        fail("비서실 기능이 빠짐: " + m)
# office 데이터는 서버에서만 받아온다 — HTML에 섹션 데이터를 직접 넣지 않는다
if "state.office.sections = [" in html:
    fail("office 섹션을 HTML에 직접 넣음")

# 15) 뷰포트·모바일 메타
for m in ['name="viewport"', 'viewport-fit=cover', 'apple-mobile-web-app-capable']:
    if m not in html:
        fail("모바일 메타 없음: " + m)

print("파일: %s / %d bytes" % (PATH, size))
print("검사 항목: %d개 id, 필터 3, 중요도 3, 정렬 3, 태그 짝, 완료 48시간 자동 삭제, 비서실+투두 단일 화면" % len(ids))
if warns:
    for w in warns:
        print("WARN", w)
if fails:
    for f in fails:
        print("FAIL", f)
    print("결과: 실패 %d건" % len(fails))
    sys.exit(1)
print("결과: 통과 (오류 0건)")
