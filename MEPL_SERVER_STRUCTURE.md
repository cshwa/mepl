# MEPL 서버 (mepl.snu.ac.kr) 디렉터리 구조 및 용도

작성일: 2026-09-14 · 조사 계정: `auto` · 조사 방법: SSH 원격 탐색

---

## 1. 서버 개요

| 항목 | 내용 |
|---|---|
| 호스트 | `mepl.snu.ac.kr` (hostname `mepl`) |
| OS | CentOS Linux 7 (Core) |
| CPU / 메모리 | 32 코어 / 94 GB |
| 접속 | `ssh auto@mepl.snu.ac.kr` (키 인증, 로컬 별칭 `ssh mepl`) |
| 계정 체계 | FreeIPA 연동 (`ipa-httpd-kdcproxy` 사용) |
| 주요 역할 | ① 연구실 홈페이지 호스팅 ② ROMS 해양순환모델 일일 자동 예보 운영 |

### 디스크 구성

| 마운트 | 장치 | 용량 | 사용률 | 용도 |
|---|---|---|---|---|
| `/` | centos-root (xfs) | 109 GB | 63% | OS, 웹서버(`/var/www`) |
| `/home` | centos-home (xfs) | 1.7 TB | 48% | 사용자 계정 홈 |
| `/data1` | sdc1 (ext4) | 7.1 TB | **98%** | YSECS 자동운영, 과거 연구 자료 |
| `/data2` | sdd1 (ext4) | 7.1 TB | **97%** | MAMS(NWP) 자동운영 본체 |

> `/data1`, `/data2`가 포화 직전입니다 (각 144 GB, 268 GB 잔여). 자세한 내용은 8장 참조.

---

## 2. 전체 구조 한눈에 보기

```
mepl.snu.ac.kr
│
├── /var/www/html ──────────── [A] 연구실 홈페이지 (PHP + Smarty + MySQL)
│     ├── data      ─(심볼릭 링크)→ /data1/auto/post           (YSECS 예보 그림)
│     └── data_NWP  ─(심볼릭 링크)→ /data2/auto/MAMS/Figure/01_NWP_1_10  (NWP 예보 그림)
│
├── /data2/auto/MAMS ───────── [B] NWP 자동운영 시스템 (= ~/MAMS, 심볼릭 링크)
│     ├── Source/   스크립트 (Shell / MATLAB / Python / Fortran)
│     ├── Data/     외부 관측·재분석 자료 + 모델 입출력
│     ├── Model/    ROMS, LTRANS 모델 본체
│     ├── Figure/   산출 그림 (홈페이지가 직접 참조)
│     ├── App/      자체 설치 소프트웨어 (netCDF, HDF5, MPI, Anaconda, FERRET 등)
│     └── Log/      일자별 실행 로그
│
├── /data1/auto ────────────── [C] YSECS 자동운영 시스템 (구형, 여전히 가동 중)
│     ├── src/      단계별 실행 스크립트 (step2 ~ step7)
│     ├── ENVI/     환경변수 파일 + 고정 입력 netCDF
│     ├── input/    현재 런 입력 파일
│     ├── output/   모델 원시 출력
│     ├── post/     후처리 그림 (홈페이지 /data 링크 대상, 4,036개 일자)
│     ├── backup/   일자별 결과 보관 (1,173개 일자)
│     └── log/      일자별 로그 (244개 일자)
│
├── /home/<계정> ───────────── [D] 연구원 개인 작업 공간 (25개 계정)
└── /data1/{nap,cskim,wrf,…}, /data2/{ykang,kimyy,stlee} ── [E] 개인·과제별 대용량 자료
```

핵심은 **하나의 홈페이지와 두 개의 독립된 ROMS 자동운영 체계**가 같은 서버에 공존한다는 점입니다. 둘은 코드도 경로도 분리되어 있고, 홈페이지는 두 체계가 만든 그림 디렉터리를 심볼릭 링크로 끌어다 보여줍니다.

---

## 3. [A] 홈페이지 — `/var/www/html`

### 3.1 기술 구성

| 요소 | 내용 |
|---|---|
| 웹서버 | Apache httpd 2.4.6 (DocumentRoot `/var/www/html`) |
| 언어 | PHP 5.4.16 |
| 템플릿 엔진 | Smarty (`libs/smarty`) |
| DB | MySQL (`mysqld` 데몬, 포트 3306) |
| 진입점 | `index.php` — `?inc=<페이지>&skin=<스킨>` 방식의 단일 진입 라우팅 |

`index.php`는 요청받은 `inc` 값으로 `src/<inc>.php`를 include 하고, 같은 이름의 `templates/<skin>/<inc>.htm`을 Smarty로 렌더링합니다. DB 접속 정보는 `configs/config.conf`에 있습니다(자격증명 포함이므로 본 문서에는 기재하지 않음).

### 3.2 디렉터리별 용도

| 경로 | 용도 |
|---|---|
| `index.php` | 전체 라우팅 진입점 |
| `login.php` / `logout.php` | 로그인·로그아웃 처리 |
| `src/` | 페이지별 PHP 로직. `board_*`(게시판), `study_*`(논문·세미나·학회), `member_*`(교수·박사·대학원생), `intro_*`(연구실 소개), `equipment.php`(장비), `admin_*`(관리자 기능 일체) |
| `templates/default/` | 위 각 페이지에 1:1 대응하는 Smarty `.htm` 템플릿 |
| `templates_c/` | Smarty 컴파일 캐시 (쓰기 권한 필요) |
| `cache/`, `configs/` | Smarty 캐시 / 설정 (`config.conf`) |
| `libs/` | Smarty, MySQL 래퍼(`mysql.class.php`), 설정 도구(`configTool.class.php`) |
| `css/`, `js/`, `images/` | 정적 자원 |
| `uploads/`, `editor_upload/` | 게시판 첨부·에디터 업로드 파일 |
| `phpMyAdmin/` | DB 웹 관리 도구 |
| `tmpData/`, `tmp_home/` | 임시 자료 |
| **`data` → `/data1/auto/post/`** | **YSECS 예보 그림을 홈페이지에 노출** |
| **`data_NWP` → `/data2/auto/MAMS/Figure/01_NWP_1_10`** | **NWP 예보 그림을 홈페이지에 노출** |

`src/study_auto.php`(YSECS)와 `src/study_auto_NWP.php`(NWP)가 위 두 링크를 읽어 예보 결과 페이지를 구성하고, `NWP_imgCropScript.php` / `imgCropScript.php`가 그림을 잘라 표시합니다.

### 3.3 백업 아카이브 — `/var/www/`

2019-09-17 시점의 홈페이지 전체 백업이 웹 루트 상위에 보관되어 있습니다.

| 파일 | 크기 | 내용 |
|---|---|---|
| `mepl2_homepage.tar.gz` | 297 MB | 홈페이지 전체 |
| `mepl2_homepage_src.tar.gz` | 15 KB | 소스만 |
| `mepl_homepage_uploads.tar.gz` | 240 MB | 업로드 파일 |
| `mepl_mysql_20190917.sql` | 298 KB | DB 덤프 |
| `mepl_homepage_maintenance.log` | 13 KB | 유지보수 기록 |

이 외에 `/var/www/git/`에 gitweb CGI가 설치되어 있습니다.

---

## 4. [B] NWP 자동운영 — `/data2/auto/MAMS` (= `~/MAMS`)

**MAMS** = 자동 모델링 시스템 본체. 서북태평양(Northwest Pacific) 1/10° ROMS 예보를 매일 수행하고, 자료동화(EnOI)와 입자추적(LTRANS)까지 포함합니다.

### 4.1 상위 디렉터리

| 경로 | 용도 |
|---|---|
| `Source/` | 모든 실행 코드 |
| `Source/Shell/` | 자동화 셸 스크립트 (아래 4.2) |
| `Source/MATLAB/` | `SBC`(대기강제력), `OBC`(경계조건), `River`(하천), `DA`(자료동화), `CJD`(창장 유량), `Transport`(수송량), `Roms_tools`, `preprocessing`, `postprocessing`, `util` |
| `Source/Python/` | `Analysis`, `DA`, `Model` |
| `Source/Fortran/EnOI_MPI_auto/` | EnOI 자료동화 MPI 코드 |
| `Source_backup_20210715/`, `Source_backup_20240626/` | 소스 스냅샷 백업 |
| `Data/` | 외부 자료 + 모델 입출력 (아래 4.3) |
| `Model/ROMS/` | ROMS 모델 (아래 4.4) |
| `Model/LTRANS/` | LTRANS 입자추적 모델 (소스 + 실행파일 + 경계 파일) |
| `Figure/` | 산출 그림 — `01_NWP_1_10`(연도별), `OISST`, `UM_global_10km`, `NOMADS`, `LTRANS` |
| `App/` | 자체 설치 소프트웨어 — netCDF 4.1.3, HDF5 1.8.6, OpenMPI(intel 3.1.4), Anaconda3(2019 / 2024.06), FERRET 6.93, kwgrib2, xconv |
| `Log/` | 연도/일자별 실행 로그 (`Log/2026/20260912/Step_*.log`) |
| `tree_d` | 과거에 떠 둔 디렉터리 트리 덤프 (292 KB) |

> `MAMS` 전체 용량은 약 **6.4 TB**로 `/data2`의 대부분을 점유합니다.

`App/runmatlab*` 계열 스크립트(`runmatlab_auto`, `runmatlab_auto_disp`, `runmatlab_auto_nodisp`)가 배치 MATLAB 실행 래퍼입니다.

### 4.2 일일 파이프라인 — `Source/Shell/Auto/Auto_all.sh`

매일 **03:00** 실행. 기준일은 `실행일 - 2일`. 로그는 `MAMS/Log/<연>/<YYYYMMDD>/`에 단계별로 남습니다.
`Auto/Step_*.sh` 대부분은 실제 스크립트가 있는 `Shell/<자료원>/`으로 향하는 심볼릭 링크입니다.

| 단계 | 스크립트 | 하는 일 |
|---|---|---|
| 001_01 | `get_UM_global_for_SBC` | 기상청 UM 전지구 10 km 예보장 내려받기 (KMA API) |
| 001_02 | `convert_UM_for_SBC` | UM GRIB → netCDF 변환 |
| 001_03 | `figure_UM_for_check` | UM 자료 검증용 그림 |
| 001_04~06 | NOMADS 계열 | GFS 대체 강제력 (현재 주석 처리, 미사용) |
| 002_01 | `get_MyOcean_for_OBC` | CMEMS(구 MyOcean) 전지구 해양 재분석 → 개방경계 조건용 |
| 003_01 | `get_OISST_for_DA` | NOAA OISST 위성 해수면온도 |
| 003_02 | `figure_OISST_for_check` | OISST 검증 그림 |
| 003_03 | `get_OSTIA_for_DA` | OSTIA 해수면온도 (자료동화 관측값) |
| 004_01 | `make_SBC_for_NWP` | UM → ROMS 표층 강제력 파일 생성 |
| 005_01 | `make_OBC_for_NWP` | CMEMS → ROMS 개방경계 파일 생성 |
| 006_01 | `make_river_for_NWP` | 하천 유출량 파일 생성 (창장 유량 반영) |
| 007_01 | `make_tides_for_NWP` | 조석 강제력 (주석 처리 — 고정 파일 사용) |
| 008_01 | `make_ens_set_for_NWP` | EnOI 앙상블 집합 구성 |
| 008_02 | `make_EnOI_obs_for_NWP` | OSTIA 기반 동화 관측자료 생성 |
| 008_03 | `EnOI_for_NWP` | EnOI 자료동화 실행 (Fortran MPI) |
| 009_01 | `make_ctrlfile_for_NWP` | ROMS 제어파일(`ocean.in`) 작성 |
| 010_01 | `preprocessing_NWP` | 실행 전 전처리 |
| 011_01 | `run_NWP` | **ROMS 본 적분 실행** |
| 012_01 | `backup_files` | 결과 백업 |
| 012_02 | `figure_NWP` | 예보 그림 생성 (→ `Figure/01_NWP_1_10`, 홈페이지 노출) |
| 013_01~04 | LTRANS 계열 | 입자추적 전처리 → 위치파일 → 실행 → 그림 |

별도로 `Auto_all_data_download_only.sh`가 **매시간(00~01시, 07~23시 10분)** 돌면서 외부 자료 내려받기만 반복 수행합니다.

### 4.3 `Data/` — 자료 저장소

| 경로 | 내용 |
|---|---|
| `UM_global_10km/` | 기상청 UM 전지구 예보장 (일자별, 1,442개) |
| `OISST/` | NOAA OISST 해수면온도 (일자별, 2,385개) |
| `CMEMS/`, `CMEMS_ostia/`, `MyOcean/` | CMEMS 해양 재분석 및 OSTIA SST |
| `OSTIA/` | OSTIA 해수면온도 |
| `NOMADS/` | GFS 계열 (현재 미사용) |
| `CJD/` | 창장(Changjiang) 다퉁(Datong) 관측소 유량 — 매시간 자동 수집 |
| `DA/` | 자료동화 중간 산출물 |
| `LTRANS/Input`, `LTRANS/Output` | 입자추적 입출력 |
| `01_NWP_1_10/` | **NWP 모델 입출력** — `Input/{SBC,OBC,river,tide}`, `Output/Daily/<연>/<월>/<일자>/` |
| `02_YS_ECS_1_33/`, `03_ES_1_20/` | 황해·동중국해 1/33°, 동해 1/20° 영역 (자리만 확보, 현 자동운영은 NWP 중심) |

`01_NWP_1_10/Input/`의 `auto01_*.nc`는 대부분 그날 만들어진 실제 파일로 향하는 **심볼릭 링크**입니다. 예컨대 `auto01_ini.nc`는 전일 자료동화 재시작 파일(`auto01_rst_DA_<일자>.nc`)을 가리켜, 하루씩 이어 도는 순환 구조를 만듭니다.

### 4.4 `Model/ROMS/`

| 경로 | 내용 |
|---|---|
| `trunk/` | **ROMS 소스 본체** (`ROMS/`, `Master/`, `Compilers/`, `Build/`, `Lib/`, `makefile`). `makefile_roms_nwp4_auto`가 NWP 자동운영용 빌드 설정 |
| `01_NWP_1_10/` | NWP 실행 디렉터리 — `auto01.in`(제어파일), `auto01_stations.in`, `auto01_floats.in`, 실행파일 `roms_nwp4_auto`, `Input/`, `Output/` |
| `02_ES_1_20/`, `03_YS_ECS_1_33/` | 동해·황해 영역 (현재 비어 있음) |

**NWP 격자**: `xi_rho` 470 × `eta_rho` 460 (서북태평양 1/10°)

---

## 5. [C] YSECS 자동운영 — `/data1/auto`

황해·동중국해(Yellow Sea / East China Sea) 영역 ROMS 예보. MAMS보다 오래된 체계이지만 **현재도 매일 정상 가동 중**입니다 (최신 결과 `post/2026091300`).

### 5.1 환경변수 — `/data1/auto/ENVI/auto_bashrc`

모든 스크립트가 맨 앞에서 이 파일을 `source` 합니다.

```sh
AUTO=/data1/auto     INPUT=$AUTO/input    SHELL=$AUTO/src      ENV=$AUTO/ENVI
POST=$AUTO/post      LOG=$AUTO/log        OUTPUT=$AUTO/output  EXEC=$AUTO/exec
BACK=$AUTO/backup    NWP_INPUT=$AUTO/NWP/input  …
```

### 5.2 디렉터리별 용도

| 경로 | 용도 |
|---|---|
| `src/` | 단계별 실행 스크립트 + MATLAB 전·후처리 코드 (`make_river_auto02.m`, `func_ROMS_surface_forcing_auto02.m`, `plot_output.m` 등) |
| `ENVI/` | 환경변수 파일 + 고정 입력 netCDF (격자 `roms_grd.nc`, 경계 `roms_bndy.nc`, 조석 `roms_tide.nc`, 하천 `roms_river.nc` 및 여러 세대의 격자·경계 파일) |
| `input/` | 현재 런 입력. 대부분 `ENVI/`로의 심볼릭 링크, 실행파일 `roms_ysecs_auto`는 `MAMS/Model/ROMS/trunk/`를 가리킴 |
| `exec/` | 실행 바이너리 — `oceanM33`(구 버전), `oceanM37`(현행, 링크), `kwgrib`, `convert`, `gifsicle`, `mpirun` |
| `output/` | 모델 원시 출력 |
| `post/` | **후처리 그림** — 일자(`YYYYMMDDHH`)별 4,036개. 홈페이지 `/data` 링크 대상 |
| `backup/` | 일자별 결과 보관 (1,173개). 30일 경과분은 `step5`가 자동 삭제 |
| `log/`, `log_old/` | 일자별 실행 로그 (244개 일자) |
| `TGD/` | 싼샤댐(Three Gorges Dam) 창장 유량 자료 — `archive_datong.csh`가 매시간 수집 |
| `NWP/` | 구 NWP 실험 (input/output/post/backup) |
| `mercatorglorys_climate/` | Mercator GLORYS 기후값 |
| `mat_tool/`, `merge/`, `previous_steps/`, `bkup_20240907/` | 보조 도구 및 과거 버전 |
| `1hh/`, `UM3km/`, `yg/`, `tmp_backup/`, `tmp_post/` | 과거 실험 잔재 |

**YSECS 격자**: `xi_rho` 386 × `eta_rho` 488

### 5.3 일일 파이프라인 — `src/auto_all.sh`

매일 **04:30** 실행. 기준일은 `실행일 - 1일`, 런타임 식별자는 `YYYYMMDD00` 형식.

| 단계 | 스크립트 | 하는 일 |
|---|---|---|
| 2 | `step2_UM2roms_frc_mepl2.sh` | UM 기상자료 → ROMS 표층 강제력 변환 |
| 2-2 | `step2_2_make_riverfile.sh` | 하천 유출 파일 생성 |
| 3 | `step3_make_roms_oceanin_r37.sh` | ROMS 제어파일 `ocean.in` 작성 (33 KB, 가장 복잡) |
| 4 | `step4_run_roms.sh` | **ROMS 본 적분 실행** |
| 5 | `step5_post.sh` | 후처리 + 30일 경과 예보 파일 자동 정리 |
| 6 | `step6_plot_out.sh` | MATLAB 그림 생성 |
| 7 | `step7_cut_fig.sh` | 그림을 홈페이지 규격(545×610)으로 크롭하고 `currents.gif` 애니메이션 생성 |

(`step2_pre.sh`는 파이프라인에서 호출되지 않는 보조 스크립트입니다.)

---

## 6. 자동 실행 일정 (`auto` 계정 crontab)

| 시각 | 작업 | 대상 |
|---|---|---|
| 매일 00:00 | crontab 자체 백업 → `MAMS/Source/Shell/Auto/crontab_bak.txt` | — |
| 매일 03:00 | `MAMS/Source/Shell/Auto/Auto_all.sh` | **NWP 전체 파이프라인** |
| 매일 04:30 | `/data1/auto/src/auto_all.sh` | **YSECS 전체 파이프라인** |
| 매일 05:00 | `make_dummy_fig.sh` | MICT 명태(pollack) 과제용 더미 그림 (스크립트에 "절대 주석 처리 금지" 명시) |
| 매시 10분 | `CJD/archive_datong.csh` | 창장 유량 수집 (MAMS 쪽) |
| 매시 15분 | `/data1/auto/TGD/archive_datong.csh` | 창장 유량 수집 (YSECS 쪽) |
| 매시 10분 (00~01, 07~23시) | `Auto_all_data_download_only.sh` | 외부 자료 내려받기 전담 |
| 매일 13:52 | `plot_surface_data_mict_auto_test.m` | MICT 과제 표층 그림 (MATLAB) |

주석 처리되어 현재 미사용인 항목: NWP 오류 메일 발송(`send_error_mail.sh`), MyOcean/OISST/NOMADS/UM 개별 내려받기(모두 `Auto_all.sh` 내부로 통합됨).

---

## 7. 기타 디렉터리

### 7.1 사용자 계정 — `/home` (25개)

`auto`(자동운영 전용), `cshwa`, `bongan`, `kmt`는 타 계정에서 읽기 가능하고, 나머지(`ygkim`, `kimyy`, `kglim`, `jhjung`, `yjtak`, `hanulsol`, `stlee`, `ykang`, `mhan`, `silver`, `bgkim`, `cskim`, `cwook`, `ekwon`, `hong`, `shaha`, `shs`, `skim`, `satgeo`, `mict`, `test`)는 `drwx------`로 보호되어 있습니다.

### 7.2 `auto` 계정 홈 — `/home/auto`

| 경로 | 용도 |
|---|---|
| `MAMS` → `/data2/auto/MAMS` | NWP 자동운영 본체 (4장) |
| `kma_api/` | 기상청 API 자료 수집 (`download_kma_api.sh`, grib/netcdf 변환) |
| `etc/` | 잡다한 보관물 — `DA_MAMS`, `nwp_1_10_1`(`roms_nwp4_xeon`, `roms_nwp4_xeon_phi` 빌드), PDAF 자료, MAMS 소스 백업 |
| `post_TEST/` | 2019년 후처리 시험 산출물 |
| `log/` | Java 로그 잔재 |
| `Documents/`, `App/`, `tmp/`, `Downloads/` | 개인 작업 공간 |
| `ext_hd{g,h,i,j}/`, `ext_hdd_test/` | 외장 디스크 마운트 지점 (현재 비어 있음) |
| `matlab_crash_dump.*` | **MATLAB 비정상 종료 덤프 429개** (8장 참조) |

### 7.3 `/data1` 기타

| 경로 | 내용 |
|---|---|
| `nap/` | UM 기상자료 원본 처리 (`UM`, `UM2`, `UM_conv`, `gUM`, 변환 스크립트) |
| `cskim/` | NWP 10 km 장기 재현 실험 (1980–2010, 2003–2011, 2006–2015), YS 3 km, CSEOF 분석 |
| `romshycom/` | ROMS–HYCOM 결합 실험 |
| `wrf/` | WRF 대기모델 및 `wrf_roms` 결합 자료 |
| `dellbackup/` | 구 시스템 백업 |

### 7.4 `/data2` 기타

| 경로 | 내용 |
|---|---|
| `ykang/` | OISST, UM, `code`, `model`, `observation`, `shell` — 개인 연구 자료 (대용량) |
| `kimyy/` | `reana_8790` 재분석 자료 |
| `stlee/` | UM 자료 |

---

## 8. 현재 점검이 필요한 사항

조사 과정에서 확인된 이상 징후입니다. 조치 여부는 판단이 필요합니다.

### 8.1 홈페이지가 내려가 있음 — 우선순위 높음

```
httpd.service  enabled / active = failed
Active: failed (Result: signal) since 2026-08-24 12:42:34 KST
Process: ExecStart=/usr/sbin/httpd ... (code=killed, signal=KILL)
"httpd.service start operation timed out. Terminating."
```

**2026년 8월 24일부터 약 3주간 Apache가 기동 실패 상태**입니다. MySQL은 정상 가동 중이므로 데이터는 보존되어 있습니다. 로그상 기동 직전에 FreeIPA 연동 단계에서 `Unable to connect to dirsrv: Timeout exceeded`가 발생했고, 이어서 httpd 자체가 시작 타임아웃으로 강제 종료되었습니다. IPA 디렉터리 서비스(`dirsrv`) 상태 확인이 출발점으로 보입니다. (상세 진단에는 root 권한이 필요합니다 — `auto` 계정으로는 `/var/log/httpd/error_log` 열람 불가.)

### 8.2 NWP 파이프라인이 첫 단계에서 적체 중

`Step_001_01_get_UM_global_for_SBC.sh`(UM 자료 내려받기) 프로세스가 **9월 12일치부터 종료되지 않고 계속 쌓여 있습니다.** 매시간 도는 `Auto_all_data_download_only.sh`가 같은 단계를 반복 기동하면서 좀비 프로세스가 누적되는 구조입니다.

- `MAMS/Log/2026/20260912/`에는 `Step_001_01` 로그 하나만 있고 이후 단계 로그가 없음 → **그 뒤 단계(ROMS 적분 포함)가 실행되지 못함**
- `MAMS/Figure/01_NWP_1_10/2026/`의 최신 월이 `09`이나, 입력 심볼릭 링크는 `20260909`에 멈춰 있음

즉 **NWP 예보는 9월 9일 전후로 사실상 중단**된 상태로 보입니다. 반면 YSECS(`/data1/auto`)는 9월 13일치까지 정상 산출되고 있습니다.

### 8.3 데이터 디스크 포화 임박

`/data1` 98% (144 GB 잔여), `/data2` 97% (268 GB 잔여). `/data2`는 사실상 `MAMS` 단일 디렉터리가 **6.4 TB**를 차지하고 있습니다 (`auto` 홈 기준 2위가 `kma_api` 20 GB, 3위 `etc` 4.1 GB로 격차가 큼). YSECS는 `step5`가 30일 경과분을 자동 정리하지만, `post/`에 4,036개, `backup/`에 1,173개 일자가 남아 있어 실제 정리 범위 점검이 필요합니다. MAMS 쪽 `Data/OISST`(2,385개), `Data/UM_global_10km`(1,442개), `Figure/UM_global_10km`(2,200개)도 누적 증가 중입니다.

### 8.4 MATLAB 비정상 종료 누적

`/home/auto`에 `matlab_crash_dump.*` 파일이 **429개**, 대부분 2026년 1월에 집중되어 있습니다. 해당 시기 그림 생성 단계가 반복 실패했을 가능성이 있습니다.

### 8.5 소프트웨어 노후화

CentOS 7(2024년 6월 지원 종료), PHP 5.4(2015년 지원 종료), Apache 2.4.6. 외부에 공개된 홈페이지인 만큼 보안 관점의 검토가 필요합니다. `phpMyAdmin`이 웹 루트에 노출되어 있는 점도 함께 확인할 사항입니다.

---

## 9. 소프트웨어 환경

| 구분 | 내용 |
|---|---|
| 컴파일러 | Intel `ifort` (composer_xe_2013_sp1.4.211), `gfortran` |
| MPI | Intel MPI (`/opt/intel/.../mpirt`), OpenMPI intel 3.1.4 (`MAMS/App/openmpi`) |
| netCDF / HDF5 | netCDF 4.1.3, HDF5 1.8.6 (`MAMS/App/`), 시스템 `ncks`(NCO) |
| Python | Anaconda3 2024.06 (`MAMS/App/anaconda3-2024.06-1`, 기본 `python`), 구버전 anaconda3 병존 |
| MATLAB | `/usr/local/bin/matlab` — 자동화는 `MAMS/App/runmatlab_auto*` 래퍼 경유 |
| 시각화 | FERRET 6.93, ImageMagick `convert`, `gifsicle`, `xconv` |
| GRIB | `kwgrib`, `kwgrib2` |
| 미설치 | `cdo`, `R` |

환경 설정은 `MAMS/Source/Shell/Auto/Auto_bashrc.sh`(MAMS용, FERRET·MPI·netCDF·HDF5·conda 경로)와 `/data1/auto/ENVI/auto_bashrc`(YSECS용, 경로 변수)로 이원화되어 있습니다.

---

## 10. 자주 쓰는 경로 요약

```sh
# 접속
ssh mepl

# 홈페이지
/var/www/html                                   # 웹 루트
/var/www/html/src/study_auto.php                # YSECS 예보 페이지
/var/www/html/src/study_auto_NWP.php            # NWP 예보 페이지

# NWP 자동운영
~/MAMS/Source/Shell/Auto/Auto_all.sh            # 파이프라인 진입점
~/MAMS/Log/<연>/<YYYYMMDD>/                     # 단계별 로그
~/MAMS/Model/ROMS/01_NWP_1_10/auto01.in         # ROMS 제어파일
~/MAMS/Data/01_NWP_1_10/Output/Daily/           # 모델 출력
~/MAMS/Figure/01_NWP_1_10/                      # 예보 그림

# YSECS 자동운영
/data1/auto/src/auto_all.sh                     # 파이프라인 진입점
/data1/auto/ENVI/auto_bashrc                    # 환경변수
/data1/auto/log/<YYYYMMDDHH>/                   # 단계별 로그
/data1/auto/post/<YYYYMMDDHH>/                  # 예보 그림
```
