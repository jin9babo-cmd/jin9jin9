# NewAgent001 (HRAnalist)

Windows 데스크톱에서 실행되는 HR 데이터 분석 에이전트 프로젝트입니다.

## 핵심 기능

- **실행 아이콘 이름**: `HRAnalist.exe`
- **메인 화면 구성**
  - 왼쪽: Gemini 기반 분석 요청 채팅 입력창
  - 왼쪽 하단: `분석하기` 버튼
  - 오른쪽: Excel 파일 업로드 영역 (파일 선택 + 드래그앤드롭)
- **업로드 제한**: `.xlsx`, `.xls`만 허용
- **분석 완료 후**: 대시보드 창 생성
  - 연령별 인원 수 (10대~60대) 막대 그래프
  - 직급별 인원 수 (JA, A, SA, M, S, 임원, 기타) 막대 그래프
  - 본부별 인원 수 (영업본부, 상품본부, 온라인사업단, 기타) 막대 그래프

## 프로젝트 구조

```bash
NewAgent001/
├─ app.py
├─ requirements.txt
├─ README.md
└─ scripts/
   └─ create_desktop_shortcut.ps1
```

## 실행 방법

1. Python 3.11+ 설치
2. 의존성 설치

```bash
pip install -r requirements.txt
```

3. Gemini API 키 설정 (선택)

```bash
set GEMINI_API_KEY=your_api_key
```

4. 실행

```bash
python app.py
```

## EXE 빌드 (Windows)

```bash
pyinstaller --noconfirm --onefile --windowed --name HRAnalist app.py
```

빌드 완료 후 `dist/HRAnalist.exe`가 생성됩니다.

## 바탕화면 아이콘 생성 (Windows PowerShell)

아래 스크립트는 `HRAnalist.exe`를 바탕화면에 `HRAnalist` 이름으로 바로가기 생성합니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\create_desktop_shortcut.ps1 -ExePath "C:\path\to\dist\HRAnalist.exe"
```

## 데이터 컬럼 가이드

Excel 파일에 아래 컬럼이 있으면 정확한 분석이 가능합니다.

- `나이` 또는 `age`
- `직급` 또는 `position`
- `본부` 또는 `department`

컬럼명이 달라도 자동 추정 로직으로 일부 동작하지만, 위 컬럼 사용을 권장합니다.


## 추가 데모: 멀티 에이전트 연예인 사진 탐색 웹앱

브라우저에서 바로 실행 가능한 단일 HTML 데모 파일 `index.html`이 포함되어 있습니다.

- 실행: 파일 탐색기에서 `index.html`을 열거나, 간단한 정적 서버로 서빙
- 특징: 프로필 확인 → 이미지 검색 → 카테고리별 부분 재검색 흐름 지원
- 구조: `CoordinatorAgent`, `ProfileAgent`, `ImageQueryAgent`, `ImageRetrievalAgent`, `RegenerationAgent`
- 현재는 mock 데이터 기반이며, 추후 이미지 검색 API 연결 지점이 코드에 TODO로 분리되어 있습니다.
