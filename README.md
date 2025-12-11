# 🔗 Etherscan Code Fetcher

Web3 버그바운티를 위한 Etherscan 스마트 컨트랙트 소스코드 자동 다운로더입니다.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-3.0+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ 주요 기능

| 기능 | 설명 |
|------|------|
| 🔍 **소스코드 다운로드** | Etherscan에서 검증된 컨트랙트 소스코드 자동 다운로드 |
| 📁 **프로젝트별 정리** | 프로젝트명으로 폴더 구조 자동 생성 |
| 🔄 **Proxy 자동 감지** | EIP-1967 기반 Proxy 컨트랙트 Implementation 자동 탐지 |
| 📦 **배치 처리** | 여러 주소를 한번에 처리 |
| 🎯 **Bug Bounty Parser** | Code4rena 등 버그바운티 페이지에서 In-Scope 컨트랙트 자동 추출 |
| 🌐 **다중 네트워크** | 10개 네트워크 지원 (Ethereum, Base, Arbitrum, Optimism, Polygon 등) |
| 💾 **커스텀 저장 경로** | 원하는 위치에 다운로드 가능 |

---

## 🚀 초기 설정

### 1. 저장소 클론

```bash
git clone https://github.com/YOUR_USERNAME/etherscan-code-fetcher.git
cd etherscan-code-fetcher
```

### 2. 가상환경 생성 및 활성화

```bash
# 가상환경 생성 (최초 1회)
python3 -m venv venv

# 가상환경 활성화
source venv/bin/activate
```

### 3. 의존성 설치

```bash
pip install -r requirements.txt
```

### 4. Etherscan API 키 발급

1. [Etherscan](https://etherscan.io) 회원가입
2. 로그인 후 우측 상단 프로필 → **API Keys** 메뉴
3. **Add** 버튼 클릭 → API 키 생성

> 💡 무료 플랜: 초당 5개 요청, 일일 100,000개 요청 가능

---

## ▶️ 실행 방법

```bash
# 가상환경 활성화 (필수)
source venv/bin/activate

# 서버 실행
python app.py
```

웹 UI 접속: [http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## 📖 사용 방법

### 🔧 Step 1: API 키 설정

1. 우측 상단 **⚙️ Settings** 클릭
2. Etherscan API Key 입력
3. (선택) Download Directory에 원하는 저장 경로 입력
4. **Save Settings** 클릭

### 📥 Step 2: 단일 컨트랙트 다운로드

1. **Project Name** 입력 (예: `Uniswap_V3`)
2. **Network** 선택
3. **Contract Address** 입력
4. **Fetch Contract** 클릭

### 📦 Step 3: 배치 다운로드

1. **Batch Fetch** 섹션으로 이동
2. 주소를 한 줄에 하나씩 입력하거나 `.txt` 파일 드래그앤드롭
3. **Fetch All Contracts** 클릭

### 🎯 Step 4: Bug Bounty Parser (NEW!)

Code4rena 등 버그바운티 페이지에서 In-Scope 컨트랙트를 자동 추출합니다.

1. **Bug Bounty Parser** 섹션으로 이동
2. 버그바운티 URL 입력 (예: `https://code4rena.com/bounties/moonwell`)
3. **🔍 Parse Contracts** 클릭
4. 추출된 컨트랙트 확인 (네트워크별로 그룹화)
5. **📥 Fetch All Supported Contracts** 클릭하여 한번에 다운로드

> ⚠️ **주의**: 많은 컨트랙트를 한번에 다운로드시 API Rate Limit에 주의하세요.

---

## 🛠️ 지원 네트워크

| 네트워크 | API | 상태 |
|----------|-----|------|
| Ethereum Mainnet | Etherscan V2 | ✅ |
| Arbitrum One | Etherscan V2 | ✅ |
| Optimism | Etherscan V2 | ✅ |
| Base | Etherscan V2 | ✅ |
| Polygon | Etherscan V2 | ✅ |
| BNB Smart Chain | Etherscan V2 | ✅ |
| Moonbeam | Moonscan | ✅ |
| Moonriver | Moonscan | ✅ |
| Sepolia Testnet | Etherscan V2 | ✅ |
| Goerli Testnet | Etherscan V2 | ✅ |

---

## 📂 폴더 구조

```
downloads/
└── Uniswap_V3/                          # 프로젝트명
    ├── UniswapV3Factory_0x1F984.../     # 일반 컨트랙트
    │   ├── contracts/
    │   │   └── UniswapV3Factory.sol
    │   └── metadata.json
    │
    └── FiatTokenProxy_0xA0b86.../       # Proxy 컨트랙트
        ├── proxy/                        # Proxy 코드
        └── implementation/               # Implementation 코드
```

---

## ⚙️ 환경 변수 설정 (선택)

`.env` 파일로 설정을 영구 저장:

```bash
cp .env.example .env
```

```env
ETHERSCAN_API_KEY=your_api_key_here
DOWNLOAD_DIR=/path/to/your/download/folder
```

> ⚠️ `.env` 파일은 Git에 커밋하지 마세요!

---

## ⚠️ 자주 하는 실수

### 1. 잘못된 네트워크 선택

**증상**: `Contract source code not verified` 오류

**해결**: 컨트랙트가 배포된 네트워크를 정확히 선택하세요.

| URL | 네트워크 |
|-----|----------|
| `etherscan.io` | Ethereum |
| `basescan.org` | Base |
| `arbiscan.io` | Arbitrum |
| `optimistic.etherscan.io` | Optimism |
| `moonscan.io` | Moonbeam |
| `moonriver.moonscan.io` | Moonriver |

> 💡 **팁**: Etherscan 페이지의 **URL을 확인**하면 네트워크를 쉽게 알 수 있습니다.

### 2. EOA(지갑) 주소 입력

**증상**: `Contract source code not verified` 오류

**원인**: 스마트 컨트랙트가 아닌 일반 지갑 주소

**확인**: Etherscan에서 `Contract`인지 `Address`인지 확인

### 3. 서버 재시작 후 API 키 초기화

**원인**: 웹 UI API 키는 메모리에만 저장됨

**해결**: `.env` 파일에 영구 저장

---

## 🔐 API 키 저장 방식

| 방식 | 저장 위치 | 지속성 |
|------|----------|--------|
| 웹 UI (Settings) | 서버 메모리 | ❌ 재시작 시 초기화 |
| `.env` 파일 | 로컬 파일 | ✅ 영구 저장 |

---

## 🧪 테스트용 컨트랙트

| 컨트랙트 | 주소 | 네트워크 | 타입 |
|----------|------|----------|------|
| USDC | `0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48` | Ethereum | Proxy |
| Uniswap V3 Factory | `0x1F98431c8aD98523631AE4a59f267346ea31F984` | Ethereum | Regular |
| WETH | `0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2` | Ethereum | Regular |
| Moonwell WETH Router | `0x31CCFB038771d9bF486Ef7c7f3A9F91bE72124C4` | Base | Regular |

---

## 📝 라이선스

MIT License

---

## 🤝 기여

버그 리포트와 기능 제안은 언제나 환영합니다!
