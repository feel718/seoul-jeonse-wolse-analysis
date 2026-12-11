"""서울 아파트 전월세 실거래가 수집 (국토교통부 API, data.go.kr 15126474)

사용법: DATA_GO_KR_KEY 환경변수에 인증키(Decoding 키)를 넣고 실행
    python collect_api.py 202301 202611 data/raw_rent.csv
"""
import os, sys, time
import xml.etree.ElementTree as ET
import pandas as pd
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

URL = "https://apis.data.go.kr/1613000/RTMSDataSvcAptRent/getRTMSDataSvcAptRent"
SEOUL_GU = {  # 법정동코드 앞 5자리
    "11110": "종로구", "11140": "중구", "11170": "용산구", "11200": "성동구", "11215": "광진구",
    "11230": "동대문구", "11260": "중랑구", "11290": "성북구", "11305": "강북구", "11320": "도봉구",
    "11350": "노원구", "11380": "은평구", "11410": "서대문구", "11440": "마포구", "11470": "양천구",
    "11500": "강서구", "11530": "구로구", "11545": "금천구", "11560": "영등포구", "11590": "동작구",
    "11620": "관악구", "11650": "서초구", "11680": "강남구", "11710": "송파구", "11740": "강동구",
}


def months(start: str, end: str):
    p = pd.period_range(pd.Period(start, "M"), pd.Period(end, "M"), freq="M")
    return [x.strftime("%Y%m") for x in p]


def fetch(key: str, lawd: str, ym: str) -> list[dict]:
    rows, page = [], 1
    while True:
        params = {"serviceKey": key, "LAWD_CD": lawd, "DEAL_YMD": ym, "numOfRows": 1000, "pageNo": page}
        for attempt in range(5):
            try:
                r = requests.get(URL, params=params, timeout=30)
                r.raise_for_status()
                break
            except requests.RequestException:
                time.sleep(2 * (attempt + 1))
        else:
            raise RuntimeError(f"요청 실패: {lawd} {ym}")
        root = ET.fromstring(r.content)
        code = root.findtext(".//resultCode")
        if code not in ("00", "000"):
            raise RuntimeError(f"API 오류 {code}: {root.findtext('.//resultMsg')}")
        items = [{c.tag: (c.text or "").strip() for c in it} for it in root.iter("item")]
        rows += items
        total = int(root.findtext(".//totalCount") or 0)
        if page * 1000 >= total:
            return rows
        page += 1


def fetch_one(key, lawd, ym, cache_dir):
    """구·월 단위로 받아 캐시 파일에 저장 (중단 후 재실행하면 이어받기)"""
    path = os.path.join(cache_dir, f"{lawd}_{ym}.csv")
    if os.path.exists(path):
        return path
    df = pd.DataFrame(fetch(key, lawd, ym))
    df["gu"] = SEOUL_GU[lawd]
    df.to_csv(path + ".tmp", index=False)
    os.replace(path + ".tmp", path)
    return path


def main(start, end, out, workers=8):
    key = os.environ["DATA_GO_KR_KEY"]
    cache_dir = os.path.join(os.path.dirname(out) or ".", "cache")
    os.makedirs(cache_dir, exist_ok=True)
    jobs = [(lawd, ym) for ym in months(start, end) for lawd in SEOUL_GU]
    with ThreadPoolExecutor(max_workers=int(workers)) as ex:
        futs = [ex.submit(fetch_one, key, lawd, ym, cache_dir) for lawd, ym in jobs]
        for i, f in enumerate(as_completed(futs), 1):
            f.result()
            if i % 50 == 0 or i == len(jobs):
                print(f"{i}/{len(jobs)}", flush=True)
    paths = [os.path.join(cache_dir, f"{l}_{y}.csv") for l, y in jobs]
    frames = [pd.read_csv(p, dtype=str) for p in paths if os.path.getsize(p) > 1]
    pd.concat(frames, ignore_index=True).to_csv(out, index=False, encoding="utf-8-sig")
    print("saved", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
