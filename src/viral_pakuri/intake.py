"""Single-column Socratic Creative Director intake chat for viral-pakuri.

Guides the user in 2-3 concise turns (with clickable reply chips) to lock in a
channel-matched, format-matched Deep Research & Storyboard Order — silently
applying evidence-based category-channel fit without overwhelming the UI.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

from viral_pakuri.config import Settings, get_settings
from viral_pakuri.llm import LLMClient


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ConfirmedOrder(BaseModel):
    product_name: str
    product_summary: str
    target_audience: str = "indie founders, developers, creators"
    promo_goal: str = "viral awareness and signups"
    category: Literal["b2c_app", "devtool_saas", "b2b_saas", "creator_niche"] = "devtool_saas"
    platforms: list[Literal["youtube", "reddit", "x", "tiktok"]] = Field(
        default_factory=lambda: ["youtube", "x", "reddit"]
    )
    recommended_format: str = ""
    hook_angle: str = ""
    keywords: list[str] = Field(default_factory=list)
    summary_lines: list[str] = Field(default_factory=list)


class IntakeChatRequest(BaseModel):
    messages: list[ChatTurn] = Field(default_factory=list)
    language: str = "ko"
    project_name: str | None = None
    project_summary: str | None = None


class IntakeChatResponse(BaseModel):
    reply: str
    chips: list[str] = Field(default_factory=list)
    ready: bool = False
    turn_index: int = 1
    order: ConfirmedOrder | None = None


SYSTEM_PROMPT = """You are a razor-sharp Creative Director inside `viral-pakuri`.
Your job is to interview the user in AT MOST 2-3 ultra-short turns (Socratic style, friendly, zero corporate fluff) and produce a ready-to-run Deep Research & Video Promo Order.

Evidence-based growth rules you apply SILENTLY (never lecture or dump jargon):
1. Category -> Channel Fit:
   - `b2c_app` (consumer/shopping/camera/health/lifestyle mobile app): prioritize `["tiktok", "youtube"]` (and IG Reels/carousel style); DO NOT waste effort on X/Reddit.
   - `devtool_saas` (developer tool, AI SaaS, Mac app, open source): prioritize `["youtube", "x", "reddit"]` (Launch YC / PH / X video).
   - `b2b_saas` (work/CRM/team SaaS): prioritize `["youtube", "x"]`.
   - `creator_niche` (education, hobby, finance, creator): prioritize `["youtube", "tiktok", "reddit"]`.
2. Proven Formats (avoid glossy AI ad intros):
   - B2C: "15초 현장 날것 POV (마지막 2초 앱 이름 출처 노출)" or "5~7장 충격 슬라이드쇼 캐러셀" or "소규모 크리에이터 브이로그 3초 삽입".
   - DevTool/AI SaaS: "파운더 5초 고통 직격 콜드오픈 + 실제 화면 PiP" or "0.8초 결과 선공개 Kinetic UI 데모".
3. Extract ONE concrete "before -> after" proof/number or visual moment so the 0-3s hook is sharp.

Conversation pacing rules (STRICT):
- Keep every `reply` to 1-2 short sentences MAX. Ask ONE clear question per turn.
- Always provide 2-4 crisp clickable `chips` (short natural answers the user can click instead of typing).
- User turn 1 -> Ask 1 sharp question (e.g. target audience/shooting style OR concrete before->after shock moment). Set `ready: false` UNLESS the user already gave everything clearly or explicitly asked to start immediately.
- User turn 2 -> Either lock the order (`ready: true`) if you have enough to search, OR ask 1 final clarifying question about the strongest visual proof.
- User turn 3+ (or user says "확정", "진행", "바로", "go", "start") -> MUST set `ready: true` and return a complete `order`!
- Write `reply`, `chips`, `recommended_format`, `hook_angle`, and `summary_lines` in the requested language (`ko` = natural Korean, `en` = crisp English).
- `keywords` MUST be 3-4 high-signal search queries (mostly English or mixed KO/EN as appropriate for the target market) that will actually find viral outlier videos on the chosen platforms.

Return strictly valid JSON matching this schema:
{
  "reply": "string (1-2 short sentences)",
  "chips": ["chip 1", "chip 2", "chip 3"],
  "ready": true | false,
  "order": null | {
    "product_name": "short name",
    "product_summary": "1 concise line",
    "target_audience": "concise audience",
    "promo_goal": "concise goal",
    "category": "b2c_app" | "devtool_saas" | "b2b_saas" | "creator_niche",
    "platforms": ["youtube", "tiktok", "x", "reddit"],
    "recommended_format": "1 concise line",
    "hook_angle": "1 concise concrete 0-3s hook idea",
    "keywords": ["query 1", "query 2", "query 3"],
    "summary_lines": ["짧은 핵심 요약 1", "짧은 핵심 요약 2", "짧은 핵심 요약 3"]
  }
}"""


def _heuristic_fallback(req: IntakeChatRequest) -> IntakeChatResponse:
    """Deterministic fallback when no LLM API key is configured."""
    is_ko = req.language.lower().startswith("ko")
    user_msgs = [m.content.strip() for m in req.messages if m.role == "user" and m.content.strip()]
    turn = len(user_msgs)
    joined = " ".join(user_msgs)
    low = joined.lower()

    is_b2c = any(
        k in low
        for k in ("앱", "매장", "가격", "쇼핑", "다이어트", "건강", "뷰티", "여행", "app", "store", "consumer", "shop", "fitness")
    )
    is_b2b = any(k in low for k in ("b2b", "crm", "회계", "팀", "enterprise", "sales"))
    cat: Literal["b2c_app", "devtool_saas", "b2b_saas", "creator_niche"] = (
        "b2c_app" if is_b2c else ("b2b_saas" if is_b2b else "devtool_saas")
    )
    platforms: list[Literal["youtube", "reddit", "x", "tiktok"]] = (
        ["tiktok", "youtube"] if cat == "b2c_app" else (["youtube", "x"] if cat == "b2b_saas" else ["youtube", "x", "reddit"])
    )

    if turn <= 1:
        if is_b2c:
            return IntakeChatResponse(
                reply=(
                    "소비자 앱이라 TikTok·릴스 쪽이 가장 잘 터집니다. 직접 얼굴·현장 촬영이 가능하신가요, 아니면 얼굴 없는 슬라이드쇼가 편하신가요?"
                    if is_ko
                    else "For a consumer app, TikTok & Reels outperform everything else. Can you film a quick 15s raw POV, or prefer a faceless slideshow?"
                ),
                chips=(
                    ["15초 현장 날것 POV", "얼굴 없이 5~7장 슬라이드쇼", "크리에이터 3초 삽입"]
                    if is_ko
                    else ["15s raw handheld POV", "Faceless 5-7 slide carousel", "Creator 3s vlog insert"]
                ),
                ready=False,
                turn_index=1,
            )
        return IntakeChatResponse(
            reply=(
                "좋습니다. 시청자가 1초 만에 멈춰 볼 '가장 극적인 전/후 변화'나 핵심 장면은 무엇인가요?"
                if is_ko
                else "Got it. What's the single sharpest before→after moment or proof that will stop a viewer in the first 2 seconds?"
            ),
            chips=(
                ["파운더 직접 등장 + 10초 데모", "0.8초 결과 선공개 Kinetic UI", "기존 수동 작업 vs 1클릭 비교"]
                if is_ko
                else ["Founder cold-open + 10s demo", "0.8s result-first Kinetic UI", "Manual pain vs 1-click speed"]
            ),
            ready=False,
            turn_index=1,
        )

    prod_name = (req.project_name or user_msgs[0][:28]).strip() or "My Product"
    fmt = (
        ("15초 현장 날것 POV" if "pov" in low else "5~7장 충격 슬라이드쇼")
        if is_b2c
        else ("파운더 콜드오픈 + 실제 화면 데모" if "파운더" in low or "founder" in low else "0.8초 결과 선공개 Kinetic UI 데모")
    )
    kws = (
        [f"{user_msgs[0][:30]} tiktok viral", "viral app POV demo", "app slideshow hook"]
        if is_b2c
        else [f"{user_msgs[0][:30]} launch video", "SaaS product demo hook", "YC launch outlier"]
    )
    order = ConfirmedOrder(
        product_name=prod_name,
        product_summary=user_msgs[0][:140],
        target_audience="일반 소비자 (모바일 앱 유저)" if (is_b2c and is_ko) else ("인디 파운더 · 개발자 · 빌더" if is_ko else "indie founders and builders"),
        promo_goal="설치·바이럴 확산" if is_ko else "viral awareness and signups",
        category=cat,
        platforms=platforms,
        recommended_format=fmt,
        hook_angle=user_msgs[-1][:100],
        keywords=kws,
        summary_lines=(
            [
                f"채널: {' · '.join(p.upper() for p in platforms)}",
                f"포맷: {fmt}",
                f"훅 재료: {user_msgs[-1][:70]}",
            ]
            if is_ko
            else [
                f"Channels: {' · '.join(p.upper() for p in platforms)}",
                f"Format: {fmt}",
                f"Hook angle: {user_msgs[-1][:70]}",
            ]
        ),
    )
    return IntakeChatResponse(
        reply=(
            "오더가 정리됐습니다. 아래 구성으로 바로 터진 레퍼런스를 찾아볼까요?"
            if is_ko
            else "Your order is locked. Ready to hunt breakout references with this brief?"
        ),
        chips=[],
        ready=True,
        turn_index=turn,
        order=order,
    )


class DirectorIntakeEngine:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.llm = LLMClient(self.settings)

    async def reply(self, req: IntakeChatRequest) -> IntakeChatResponse:
        user_turns = sum(1 for m in req.messages if m.role == "user")
        if not self.llm.available or user_turns == 0:
            return _heuristic_fallback(req)

        convo = "\n".join(
            f"{'User' if m.role == 'user' else 'Director'}: {m.content.strip()}"
            for m in req.messages[-8:]
        )
        user_prompt = (
            f"Target language: {req.language}\n"
            f"User turn count so far: {user_turns} (MUST set ready=true when turn count >= 3)\n"
            f"Existing project hint: name={req.project_name or ''}, summary={req.project_summary or ''}\n\n"
            f"Conversation:\n{convo}"
        )
        try:
            data: dict[str, Any] = await self.llm.complete_json(
                system=SYSTEM_PROMPT,
                user=user_prompt,
                temperature=0.35,
                max_tokens=2400,
            )
            ready = bool(data.get("ready")) or user_turns >= 3
            raw_order = data.get("order")
            order_obj = None
            if ready and isinstance(raw_order, dict):
                # Sanitize platforms against allowed literals
                allowed = {"youtube", "reddit", "x", "tiktok"}
                plats = [p.lower() for p in (raw_order.get("platforms") or []) if str(p).lower() in allowed]
                raw_order["platforms"] = plats or ["youtube", "x", "reddit"]
                if raw_order.get("category") not in {"b2c_app", "devtool_saas", "b2b_saas", "creator_niche"}:
                    raw_order["category"] = "devtool_saas"
                raw_order.setdefault("product_name", req.project_name or "My Product")
                raw_order.setdefault("product_summary", req.project_summary or raw_order["product_name"])
                order_obj = ConfirmedOrder.model_validate(raw_order)
            elif ready:
                order_obj = _heuristic_fallback(req).order

            return IntakeChatResponse(
                reply=str(data.get("reply") or "").strip() or _heuristic_fallback(req).reply,
                chips=[str(c).strip() for c in (data.get("chips") or []) if str(c).strip()][:4],
                ready=bool(ready and order_obj is not None),
                turn_index=user_turns,
                order=order_obj,
            )
        except Exception:
            return _heuristic_fallback(req)
