from __future__ import annotations

import re
import unicodedata


REGIONS = (
    "서울", "부산", "대구", "인천", "광주", "대전", "울산", "세종", "경기",
    "강원", "충북", "충남", "전북", "전남", "경북", "경남", "제주",
)
USE_CHARS = "가거고구나너노누다더도두라러로루마머모무바배버보부사서소수아어오우자저조주지하허호"
FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")
REGION_PATTERN = "|".join(REGIONS)
PLATE_PATTERN = re.compile(
    # 지역 번호판은 지역명 뒤 숫자가 1~2자리뿐이다. 3자리를 허용하면 '서울120나6981' 같은 오인식이 통과한다.
    rf"(?:(?:{REGION_PATTERN})\d{{1,2}}|\d{{2,3}})[{re.escape(USE_CHARS)}]\d{{4}}"
)
REGIONAL_OCR_ZERO = re.compile(
    rf"((?:{REGION_PATTERN})[\s·-]*)[Oo]"
    rf"(?=[\s·-]*[{re.escape(USE_CHARS)}][\s·-]*[0-9]{{4}}(?![0-9]))"
)


def normalize(value: str) -> str:
    text = unicodedata.normalize("NFC", value or "").translate(FULLWIDTH_DIGITS)
    text = REGIONAL_OCR_ZERO.sub(r"\g<1>0", text)
    return re.sub(r"[^0-9가-힣]", "", text)


def extract_plate(value: str) -> tuple[str, bool]:
    cleaned = normalize(value)
    matches = [
        match for match in PLATE_PATTERN.finditer(cleaned)
        # '서울120나6981'의 '120나6981'처럼 지역명 바로 뒤의 일반 번호는 지역 번호판 오인식이다.
        if match.group().startswith(REGIONS) or cleaned[max(0, match.start() - 2):match.start()] not in REGIONS
    ]
    if not matches:
        return cleaned, False
    matches.sort(key=lambda match: (-bool(match.group().startswith(REGIONS)), -len(match.group()), match.start()))
    return matches[0].group(), True
