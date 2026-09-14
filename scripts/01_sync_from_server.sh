#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# mepl 서버 -> 로컬 원본 자료 복사 (읽기 전용)
#
# 이 스크립트는 서버에서 '가져오기만' 합니다. rsync 는 항상 원격을 source,
# 로컬을 destination 으로 두며, 서버에 쓰는 옵션(--delete 등)은 쓰지 않습니다.
# 서버의 어떤 파일도 변경하거나 삭제하지 않습니다.
#
# 모델(ROMS) 예보 그림은 대상이 아닙니다. 홈페이지 자체와 그 콘텐츠만 가져옵니다.
#
# 사용법:  bash scripts/01_sync_from_server.sh [db|web|source|all]
# ---------------------------------------------------------------------------
set -euo pipefail

HOST="${MEPL_HOST:-mepl}"                  # ~/.ssh/config 의 별칭
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RAW="$ROOT/data/raw"

# macOS 기본 rsync(openrsync)와 GNU rsync 모두에서 동작하는 최소 옵션
RS=(rsync -rlt)

log() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

# 1) 콘텐츠 원본: 운영 중인 MySQL 을 그대로 덤프
#
#    서버에 파일을 만들지 않는다. 원격에서 mysqldump 를 돌려 표준출력으로 흘려받아
#    로컬에 저장한다. 자격증명은 원격에서만 읽고 로컬에 남기지 않는다.
#    --default-character-set=binary 로 떠야 한글이 깨지지 않는다(테이블이 latin1 인데
#    내용은 UTF-8 바이트라서).
sync_db() {
  log "운영 DB 덤프 (홈페이지 글/구성원/논문 등 콘텐츠 원본)"
  mkdir -p "$ROOT/data/db"
  ssh -o BatchMode=yes "$HOST" 'bash -s' > "$ROOT/data/db/mepl_current.sql" <<'REMOTE'
CONF=/var/www/html/configs/config.conf
host=$(grep -i "^ *hostName" $CONF | head -1 | sed 's/.*=//' | tr -d " \"'")
user=$(grep -i "^ *userName" $CONF | head -1 | sed 's/.*=//' | tr -d " \"'")
pass=$(grep -i "^ *userPass" $CONF | head -1 | sed 's/.*=//' | tr -d " \"'")
db=$(grep   -i "^ *dbName"   $CONF | head -1 | sed 's/.*=//' | tr -d " \"'")
mysqldump --default-character-set=binary --single-transaction \
          --socket=/var/lib/mysql/mysql.sock \
          -h "$host" -u "$user" -p"$pass" "$db"
REMOTE
  echo "  -> data/db/mepl_current.sql ($(du -h "$ROOT/data/db/mepl_current.sql" | cut -f1))"
}

# 2) 정적 자산: 업로드 파일, 이미지, 스타일
sync_web() {
  log "홈페이지 정적 자산 (uploads/editor_upload/images/css/js)"
  mkdir -p "$RAW/web"
  for d in uploads editor_upload images css js; do
    "${RS[@]}" "$HOST:/var/www/html/$d/" "$RAW/web/$d/"
  done

  # 메인 페이지 상자에 들어가는 애니메이션 GIF (수온/염분/해류 × 황해, 북서태평양)
  log "메인 페이지 애니메이션 GIF"
  mkdir -p "$RAW/web/tmpData/gifs" "$RAW/web/tmpData/NWP/gifs"
  "${RS[@]}" "$HOST:/var/www/html/tmpData/gifs/" "$RAW/web/tmpData/gifs/"
  "${RS[@]}" "$HOST:/var/www/html/tmpData/NWP/gifs/" "$RAW/web/tmpData/NWP/gifs/"
}

# 3) 참고용 원본 소스: PHP 로직 + Smarty 템플릿 (정적 변환 시 구조 참고)
#    configs/config.conf 는 DB 자격증명이 들어 있어 제외합니다.
sync_source() {
  log "홈페이지 소스 (정적 변환 참고용)"
  mkdir -p "$RAW/web/_source"
  for d in src templates; do
    "${RS[@]}" "$HOST:/var/www/html/$d/" "$RAW/web/_source/$d/"
  done
  "${RS[@]}" "$HOST:/var/www/html/index.php" "$RAW/web/_source/"
}

case "${1:-all}" in
  db)     sync_db ;;
  web)    sync_web ;;
  source) sync_source ;;
  all)    sync_db; sync_source; sync_web ;;
  *)      echo "사용법: $0 [db|web|source|all]" >&2; exit 1 ;;
esac

log "완료 — 로컬 원본 용량"
du -sh "$ROOT/data/db" "$RAW"/* 2>/dev/null || true
