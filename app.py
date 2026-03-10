import os
import re
import sys
from dataclasses import dataclass
from typing import Dict, Optional

import pandas as pd
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


def normalize_col(name: str) -> str:
    return re.sub(r"\s+", "", str(name).strip().lower())


@dataclass
class HRStats:
    age_counts: Dict[str, int]
    position_counts: Dict[str, int]
    dept_counts: Dict[str, int]


class FileDropArea(QLabel):
    def __init__(self) -> None:
        super().__init__("Excel 파일을 여기에 드래그하세요\n또는 아래 버튼으로 파일 선택")
        self.setAlignment(Qt.AlignCenter)
        self.setAcceptDrops(True)
        self.setStyleSheet(
            "border: 2px dashed #6C7A89; border-radius: 10px; padding: 16px; font-size: 14px;"
        )
        self.file_path: Optional[str] = None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        urls = event.mimeData().urls()
        if not urls:
            return

        path = urls[0].toLocalFile()
        if path.lower().endswith((".xlsx", ".xls")):
            self.file_path = path
            self.setText(f"선택된 파일:\n{path}")
        else:
            QMessageBox.warning(self, "업로드 제한", "Excel(.xlsx/.xls) 파일만 업로드 가능합니다.")


class DashboardWindow(QMainWindow):
    def __init__(self, stats: HRStats):
        super().__init__()
        self.setWindowTitle("HRAnalist - 분석 대시보드")
        self.resize(1100, 700)

        container = QWidget()
        layout = QVBoxLayout(container)

        fig = Figure(figsize=(12, 7))
        canvas = FigureCanvas(fig)

        ax1 = fig.add_subplot(131)
        ax2 = fig.add_subplot(132)
        ax3 = fig.add_subplot(133)

        self._plot_bar(ax1, "연령별 인원 수", stats.age_counts)
        self._plot_bar(ax2, "직급별 인원 수", stats.position_counts)
        self._plot_bar(ax3, "본부별 인원 수", stats.dept_counts)

        fig.tight_layout()
        layout.addWidget(canvas)

        self.setCentralWidget(container)

    @staticmethod
    def _plot_bar(ax, title: str, data: Dict[str, int]) -> None:
        labels = list(data.keys())
        values = list(data.values())
        ax.bar(labels, values)
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=35)
        for i, v in enumerate(values):
            ax.text(i, v, str(v), ha="center", va="bottom", fontsize=9)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("HRAnalist")
        self.resize(1000, 600)

        self.drop_area = FileDropArea()
        self.dashboard: Optional[DashboardWindow] = None

        root = QWidget()
        main_layout = QHBoxLayout(root)

        # Left panel: Gemini prompt/chat request area
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_title = QLabel("Gemini 분석 요청")
        left_title.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.chat_input = QTextEdit()
        self.chat_input.setPlaceholderText(
            "예: 퇴사 위험도가 높은 연령/직급/본부 조합을 중점으로 분석해 주세요."
        )

        self.analyze_button = QPushButton("분석하기")
        self.analyze_button.clicked.connect(self.run_analysis)

        left_layout.addWidget(left_title)
        left_layout.addWidget(self.chat_input)
        left_layout.addWidget(self.analyze_button)

        # Right panel: file upload
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_title = QLabel("Excel 파일 업로드")
        right_title.setStyleSheet("font-size: 16px; font-weight: bold;")

        self.pick_button = QPushButton("내 컴퓨터에서 파일 찾기")
        self.pick_button.clicked.connect(self.pick_file)

        right_layout.addWidget(right_title)
        right_layout.addWidget(self.drop_area)
        right_layout.addWidget(self.pick_button)

        main_layout.addWidget(left, 1)
        main_layout.addWidget(right, 1)

        self.setCentralWidget(root)

    def pick_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Excel 파일 선택",
            "",
            "Excel Files (*.xlsx *.xls)",
        )
        if file_path:
            self.drop_area.file_path = file_path
            self.drop_area.setText(f"선택된 파일:\n{file_path}")

    def run_analysis(self) -> None:
        file_path = self.drop_area.file_path
        if not file_path:
            QMessageBox.warning(self, "파일 필요", "분석할 Excel 파일을 먼저 업로드해 주세요.")
            return

        try:
            df = pd.read_excel(file_path)
            stats = self._build_stats(df)
            user_prompt = self.chat_input.toPlainText().strip()
            self._call_gemini(user_prompt, df)

            self.dashboard = DashboardWindow(stats)
            self.dashboard.show()
            QMessageBox.information(self, "완료", "분석이 완료되어 대시보드를 생성했습니다.")
        except Exception as exc:
            QMessageBox.critical(self, "분석 실패", f"오류가 발생했습니다.\n{exc}")

    def _call_gemini(self, user_prompt: str, df: pd.DataFrame) -> Optional[str]:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            return None

        try:
            import google.generativeai as genai

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")

            sample = df.head(20).to_csv(index=False)
            prompt = (
                "다음은 인사 데이터 샘플입니다. 사용자의 강조 요청을 반영하여 핵심 인사이트를 요약해 주세요.\n\n"
                f"[사용자 요청]\n{user_prompt or '일반 분석'}\n\n"
                f"[데이터 샘플]\n{sample}"
            )
            _ = model.generate_content(prompt)
            return "ok"
        except Exception:
            return None

    def _build_stats(self, df: pd.DataFrame) -> HRStats:
        col_map = {normalize_col(c): c for c in df.columns}

        age_col = self._pick_col(col_map, ["나이", "age"])
        pos_col = self._pick_col(col_map, ["직급", "position"])
        dept_col = self._pick_col(col_map, ["본부", "department"])

        age_counts = self._count_ages(df[age_col] if age_col else pd.Series(dtype=float))
        pos_counts = self._count_positions(df[pos_col] if pos_col else pd.Series(dtype=str))
        dept_counts = self._count_departments(df[dept_col] if dept_col else pd.Series(dtype=str))

        return HRStats(age_counts=age_counts, position_counts=pos_counts, dept_counts=dept_counts)

    @staticmethod
    def _pick_col(col_map: Dict[str, str], candidates) -> Optional[str]:
        for c in candidates:
            key = normalize_col(c)
            if key in col_map:
                return col_map[key]
        return None

    @staticmethod
    def _count_ages(series: pd.Series) -> Dict[str, int]:
        bins = {
            "10대": 0,
            "20대": 0,
            "30대": 0,
            "40대": 0,
            "50대": 0,
            "60대": 0,
        }
        for value in series.dropna():
            try:
                age = int(value)
                decade = (age // 10) * 10
                key = f"{decade}대"
                if key in bins:
                    bins[key] += 1
            except Exception:
                continue
        return bins

    @staticmethod
    def _count_positions(series: pd.Series) -> Dict[str, int]:
        targets = ["JA", "A", "SA", "M", "S", "임원", "기타"]
        counts = {k: 0 for k in targets}
        for value in series.fillna(""):
            txt = str(value).strip().upper()
            if txt in {"JA", "A", "SA", "M", "S"}:
                counts[txt] += 1
            elif "임원" in str(value):
                counts["임원"] += 1
            else:
                counts["기타"] += 1
        return counts

    @staticmethod
    def _count_departments(series: pd.Series) -> Dict[str, int]:
        targets = ["영업본부", "상품본부", "온라인사업단", "기타"]
        counts = {k: 0 for k in targets}
        for value in series.fillna(""):
            txt = str(value).strip()
            if txt in {"영업본부", "상품본부", "온라인사업단"}:
                counts[txt] += 1
            else:
                counts["기타"] += 1
        return counts


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyleSheet("QWidget { font-family: 'Malgun Gothic', 'Segoe UI'; }")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
