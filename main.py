# -*- coding: utf-8 -*-
"""기록 CSV를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py
"""

import csv

import argparse
from pathlib import Path

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except:
        return []

    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {
        "수치가 비어 있음": 0,
        "숫자가 아님": 0,
        "범위 밖": 0,
        "중복": 0,
    }
    이미_본 = set()

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        기록 = (행[설정["날짜열"]], 분류, 값)

        if 기록 in 이미_본:
            버림["중복"] += 1
            continue

        이미_본.add(기록)
        남김.append(기록)

    return 남김, 버림


def 분류별_집계하기(남김):
    """분류별 합계·건수·최댓값과 전체합을 한 번에 계산한다."""
    합계 = {}
    건수 = {}
    최대 = {}
    전체합 = 0

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 합계:
            합계[분류] = 0
            건수[분류] = 0
            최대[분류] = 값

        합계[분류] = 합계[분류] + 값
        건수[분류] = 건수[분류] + 1

        if 값 > 최대[분류]:
            최대[분류] = 값

        전체합 = 전체합 + 값

    return 합계, 건수, 최대, 전체합


def 분류별_출력하기(제목, 결과, 단위):
    """분류별 결과를 값이 큰 순서대로 출력한다."""
    print()
    print("[%s]" % 제목)

    for 분류 in sorted(결과, key=lambda k: -결과[k]):
        print("  %-12s %10s %s" % (
            분류,
            format(결과[분류], ","),
            단위,
        ))


def 분석하고_출력하기(남김, 설정):
    """분류별 합계·건수·최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]

    합계, 건수, 최대, 전체합 = 분류별_집계하기(남김)

    분류별_출력하기("분류별 합계", 합계, 단위)
    분류별_출력하기("분류별 건수", 건수, "건")
    분류별_출력하기("분류별 최댓값", 최대, 단위)

    print()
    if len(남김) > 0:
        print("전체 평균: %.1f %s" % (전체합 / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")

def 찾기(남김, 검색어, 단위):
    """정제된 기록에서 분류가 정확히 일치하는 결과를 출력한다."""
    검색어 = 검색어.strip()

    if 검색어 == "":
        print("\n검색어를 입력해 주세요.")
        return

    결과 = [기록 for 기록 in 남김 if 기록[1] == 검색어]

    if not 결과:
        print("\n'%s' 검색 결과가 없습니다." % 검색어)
        return

    값들 = [기록[2] for 기록 in 결과]

    print("\n[%s 검색 결과]" % 검색어)
    print("건수: %d건" % len(결과))
    print("합계: %s %s" % (format(sum(값들), ","), 단위))
    print("최댓값: %s %s" % (format(max(값들), ","), 단위))


def 결과_내보내기(남김, 경로):
    """정제된 기록의 분류별 집계 결과를 새 CSV 파일로 저장한다."""
    합계 = {}
    건수 = {}
    최댓값 = {}

    for 날짜, 분류, 값 in 남김:
        if 분류 not in 합계:
            합계[분류] = 0
            건수[분류] = 0
            최댓값[분류] = 값

        합계[분류] += 값
        건수[분류] += 1

        if 값 > 최댓값[분류]:
            최댓값[분류] = 값

    with open(경로, "w", encoding="utf-8-sig", newline="") as 파일:
        작성기 = csv.writer(파일)

        작성기.writerow(["분류", "건수", "합계", "최댓값"])

        for 분류 in sorted(합계, key=lambda 항목: -합계[항목]):
            작성기.writerow([
                분류,
                건수[분류],
                합계[분류],
                최댓값[분류],
            ])

def main(검색어=None, 내보낼_경로=None):
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    if 검색어 is not None:
        찾기(남김, 검색어, 설정["단위"])

    if 내보낼_경로 is not None:
        원본_경로 = Path(설정["파일"]).resolve()
        결과_경로 = Path(내보낼_경로).resolve()

        if 결과_경로 == 원본_경로:
            print("\n원본 CSV와 같은 경로에는 결과를 저장할 수 없습니다.")
        else:
            결과_내보내기(남김, 내보낼_경로)
            print("\n결과를 저장했습니다: %s" % 내보낼_경로)

if __name__ == "__main__":
    파서 = argparse.ArgumentParser(
        description="기록 CSV를 분석하고 선택한 기능을 실행합니다."
    )

    파서.add_argument(
        "--찾기",
        help="정확히 일치하는 분류를 검색합니다.",
    )

    파서.add_argument(
        "--내보내기",
        help="분류별 집계 결과를 저장할 CSV 파일 경로입니다.",
    )

    인자 = 파서.parse_args()

    main(
        검색어=인자.찾기,
        내보낼_경로=인자.내보내기,
    )