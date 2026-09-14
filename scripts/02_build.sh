#!/usr/bin/env bash
# 로컬 전체 빌드: DB 덤프 파싱 -> 업로드 파일 추리기/최적화 -> 정적 사이트 생성 -> 검증
#
# 서버 원본(data/raw)과 DB 덤프(data/db)가 이미 받아져 있어야 한다.
#   bash scripts/01_sync_from_server.sh all
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

log() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

log "1/4 DB 덤프 -> JSON"
python3 build/sqlparse.py

log "2/4 업로드 파일 추리기 + 최적화"
python3 build/optimize_media.py

log "3/4 정적 사이트 생성"
python3 build/build.py

log "4/4 링크 검증"
python3 build/check_links.py

log "미리보기"
echo "  python3 -m http.server -d site 8000   ->   http://localhost:8000"
