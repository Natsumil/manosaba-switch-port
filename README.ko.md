<div align="center">

<p>
  <a href="./README.md">English</a> &nbsp;|&nbsp; <a href="./README.ja.md">日本語</a> &nbsp;|&nbsp; <a href="./README.zh-CN.md">简体中文</a> &nbsp;|&nbsp; <a href="./README.zh-TW.md">繁體中文</a> &nbsp;|&nbsp; <strong>한국어</strong>
</p>

# ⚖️ ManosabaSwitchPort

**Nintendo Switch판 《마법소녀의 마녀재판》(魔法少女ノ魔女裁判) 추가 요소를 Steam(PC)판으로 이식하는 BepInEx 6 플러그인 & 로컬 에셋 변환 도구**

[![Release](https://img.shields.io/github/v/release/Natsumil/manosaba-switch-port?style=for-the-badge&color=8b1e3f)](https://github.com/Natsumil/manosaba-switch-port/releases/latest)
[![Platform](https://img.shields.io/badge/Steam-Ver.%201.1.2-1b2838?style=for-the-badge&logo=steam)](https://store.steampowered.com/)
[![BepInEx](https://img.shields.io/badge/BepInEx-6%20IL2CPP-4a6fa5?style=for-the-badge)](https://builds.bepinex.dev/projects/bepinex_be)
[![Unity](https://img.shields.io/badge/Unity-6000.0.48f1%20D3D11-222222?style=for-the-badge&logo=unity)](https://unity.com/)
[![Assets](https://img.shields.io/badge/Game%20Assets-Zero%20Included-2e7d32?style=for-the-badge)](#저작권-및-에셋-미포함-안내)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](./LICENSE)

<br/>

<img src="./docs/images/title_screen.jpg" alt="Steam PC판에서 구동 중인 엔딩 후 3번째 타이틀 스틸 3_1 및 TitleScreenEffect_3" width="88%" />

<sub>*Steam (Direct3D 11) 환경에서 네이티브로 구동 중인 엔딩 후 3번째 타이틀 스틸(`3_1`)과 실시간 타이틀 이펙트 `TitleScreenEffect_3`.*</sub>

</div>

---

## 🎬 인게임 미리보기 — 스몰 컷인 (Steam PC / D3D11)

<table>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_ema.gif" alt="에마 스몰 컷인" width="100%" /><br/>
      <sub><b>사쿠라바 에마</b> (<code>CutinSmall_Ema</code>)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_meruru.gif" alt="메루루 스몰 컷인" width="100%" /><br/>
      <sub><b>히카미 메루루</b> (<code>CutinSmall_Meruru</code>)</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_alisa.gif" alt="아리사 스몰 컷인" width="100%" /><br/>
      <sub><b>시도 아리사</b> (<code>CutinSmall_Alisa</code>)</sub>
    </td>
    <td align="center" width="50%">
      <img src="./docs/images/cutin_sherry.gif" alt="셰리 스몰 컷인" width="100%" /><br/>
      <sub><b>타치바나 셰리</b> (<code>CutinSmall_Sherry</code>)</sub>
    </td>
  </tr>
</table>

<p align="center">
  <sub>*13명 전원의 스몰 컷인 연출을 지원하며, Steam Ver. 1.1.2에서 커스텀 <code>GreyScale</code> / <code>Background_Moya</code> / <code>Chara_Shadow</code> / <code>GlassBreakRadial</code> D3D11 셰이더로 네이티브 구동됩니다.*</sub>
</p>

---

## 저작권 및 에셋 미포함 안내

> [!IMPORTANT]
> 본 저장소에는 저작권이 있는 게임 에셋(이미지, 음성, 셰이더, 스크립트, AssetBundle 등), 암호화 키, 복호화 코드, DRM 우회 로직이 **일체 포함되어 있지 않습니다**.
> 사용자가 직접 보유한 **Steam 정품 게임**과 **이미 추출된 Switch판 RomFS 폴더**를 사용해 로컬 PC에서 포맷 변환 및 셰이더 컴파일을 수행하는 방식입니다.

---

## ✨ 이식되는 요소 (Steam 순정 vs. ManosabaSwitchPort)

| 항목 | Steam 순정 | ManosabaSwitchPort 적용 후 |
| :--- | :---: | :--- |
| **이벤트 스틸 & 갤러리** | 61장 | **69장** (+신규 8장면 / 16종 텍스처: `3_1`, `710_1–8`, `720_1`, `730_1`, `740_1`, `750_1–2`, `760_1`, `770_1` + Switch판 갤러리 정렬) |
| **재판 스몰 컷인** | 없음 | **소녀 13명 전원** (`CutinSmall_Alisa` – `CutinSmall_Sherry`), 캐릭터별 `GreyScale` 컬러 커브 및 `Background_Moya` D3D11 셰이더 완벽 대응 |
| **듀오 & W 이의있음 컷인** | 기본만 | **듀오 컷인 4종 (`CutinW1`–`W4`)** + **`ObjectionCutIn_w`** (`SwitchSpriteLocalCoords` 스테인드글라스 UV 리매핑 지원) |
| **신규 보이스 & 효과음** | 기본만 | **신규 공통 재판 보이스 9종** + **신규 효과음 5종** (유리 균열 / 파쇄 / 반짝임 등) |
| **타이틀 화면 이펙트** | 정지 화상 | **애니메이션 타이틀 이펙트 3종** (`TitleScreenEffect_1`–`3`: `Fog` / `Fog_Hiro` / `Noise`) + 엔딩 후 3번째 타이틀 스틸 `3_1` |
| **시나리오 연출 보완** | PC판 스크립트 | **Switch판 스크립트 24개 번들 전체** (Steam 호환 패치 자동 적용: `ExecutionUI → ExecutionButton`, Escape `ToggleUI` 암전 방지) |
| **원본 파일 보존** | — | **100% 비파괴 설치** — `BepInEx\plugins\ManosabaSwitchPort\` 내부에만 설치되며 원본 게임 파일과 세이브 데이터를 건드리지 않음 |

---

## ⚙️ 로컬 변환 파이프라인

```mermaid
flowchart LR
    SW["추출된 Switch RomFS<br/>(83 AssetBundles + catalog.bin)"] --> CONV["convert_switch_assets.py<br/>• Unity 6000.0.72f1 → 6000.0.48f1<br/>• Tegra X1 Block-Linear 텍스처 언스위즐<br/>• 스크립트 호환 및 외부 CAB 자동 리매핑"]
    ST["로컬 Steam판 게임<br/>(Ver. 1.1.2)"] --> SHAD["build_d3d11_shaders.py<br/>• 커스텀 HLSL 9종 → DXBC (ctypes d3dcompiler_47)<br/>• Steam 네이티브 URP 셰이더 이식"]
    CONV --> OUT["BepInEx/plugins/ManosabaSwitchPort/<br/>• 변환된 83개 번들 + manifest.json<br/>• ManosabaSwitchPort.dll"]
    SHAD --> OUT
    OUT --> RUN["런타임 후킹 (BepInEx 6 IL2CPP)<br/>• Priority-0 Addressables Locator<br/>• CacheLocations 인플레이스 병합<br/>• SwitchTitleScreenEffect & SwitchSpriteLocalCoords"]
```

---

## 📦 필요 환경

1. **Steam판 《마법소녀의 마녀재판》** (`Ver. 1.1.2`)
2. **BepInEx 6 (Unity.IL2CPP / win-x64)**
   - [BepInEx Bleeding Edge](https://builds.bepinex.dev/projects/bepinex_be)에서 `BepInEx-Unity.IL2CPP-win-x64`를 내려받아 `manosaba.exe`와 같은 폴더에 압축 해제하세요.
3. **Python 3.10+** ([python.org](https://www.python.org/)) — **표준 라이브러리만 사용, `pip install` 불필요!**
4. 직접 준비한 **추출 완료 Switch판 RomFS 폴더** (`Data\StreamingAssets\aa\Switch\` 및 `catalog.bin` 포함)

> [!TIP]
> **외부 패키지 불필요 · Node.js 불필요 · .NET SDK 불필요!**
> 텍스처 언스위즐과 LZ4 처리는 순수 Python 3로 동작하며, 커스텀 D3D11 셰이더 9종은 `ctypes`로 Windows 기본 내장 `d3dcompiler_47.dll`을 직접 호출해 컴파일합니다(전체 약 7초 소요).

---

## 🚀 빠른 설치

1. [**Releases**](https://github.com/Natsumil/manosaba-switch-port/releases/latest)에서 최신 **`ManosabaSwitchPort_Public_v1.0.0.zip`**을 다운로드하여 압축 해제합니다.
2. **`setup.bat`**을 더블클릭합니다.
3. 자동 감지된 Steam 게임 폴더를 확인합니다(감지되지 않으면 `manosaba.exe`가 있는 폴더를 드래그 앤 드롭).
4. **추출 완료된 Switch RomFS 폴더**를 드래그 앤 드롭하고 **Enter**를 누릅니다.
5. 약 10초 후 변환과 셰이더 컴파일이 완료되면 평소처럼 Steam에서 게임을 실행하세요!

---

## 🛠️ 설정 및 디버그 메뉴 (선택)

설치 후 `BepInEx\config\com.manosaba.switchport.cfg`에서 설정을 변경할 수 있습니다:

```ini
[Debug]
EnableDebugMenu = false  # true로 변경하면 인게임에서 F9로 디버그 메뉴를 열 수 있습니다
```

<details>
<summary><strong>📋 F9 디버그 메뉴 기능 보기 (선택)</strong></summary>

`EnableDebugMenu = true`로 설정하면 게임 중 언제든 **`F9`** 키로 5개 탭의 디버그 창을 열 수 있습니다:
- **CutIns**: 13명 전원의 `CutinSmall_*`, `CutinW1`–`W4`, `ObjectionCutIn_w`를 어느 화면에서나 즉시 미리보기.
- **Title**: `TitleScreenEffect_1`–`3` 미리보기 및 `g_gameProgress`(`0` / `6` / `12`) 원클릭 전환/복원.
- **Stills**: 신규 Switch 스틸 16장 미리보기 및 갤러리 69슬롯 일괄 해금.
- **Audio**: 신규 효과음 5종 및 신규 공통 재판 보이스 9종 미리듣기.
- **Scenes**: 440개 전체 스크립트 스토리 브라우저(챕터/파트 필터, 행 번호 및 `#라벨` 점프, `*_TrialInit` 자동 초기화).

</details>

<details>
<summary><strong>❓ 문제 해결</strong></summary>

- **모드가 적용되지 않고 순정으로 실행됨**: `manosaba.exe`와 같은 폴더에 `winhttp.dll`과 `BepInEx\`가 있는지 확인하고 `BepInEx\LogOutput.log`를 확인해 주세요.
- **Steam Deck / Linux (Proton)**: Steam 실행 옵션에 `WINEDLLOVERRIDES="winhttp=n,b" %command%`를 추가해 주세요.
- **제거**: `BepInEx\plugins\ManosabaSwitchPort\` 폴더만 삭제하면 원본 파일과 세이브 데이터에 영향 없이 완전히 복원됩니다.

</details>

---

## 📄 라이선스

[MIT License](./LICENSE)에 따라 배포됩니다.
