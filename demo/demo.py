#!/usr/bin/env python3
"""
Hermes 自适应学习助手 — 诊断 Demo

运行方式：
    export DEEPSEEK_API_KEY="sk-your-key"
    python demo.py

或者：
    DEEPSEEK_API_KEY="sk-your-key" python demo.py

此脚本模拟「老师点击学生详情页 → AI 自动生成诊断报告」的完整流程。
"""

import json
import os
import sys
from datetime import datetime

# ── 配置 ──────────────────────────────────────────────

API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
API_URL = "https://api.deepseek.com/v1/chat/completions"
MODEL = "deepseek-chat"

# ── 加载 Skill 和模拟数据 ─────────────────────────────

def load_file(path):
    """加载项目文件"""
    base = os.path.dirname(os.path.abspath(__file__))
    full = os.path.join(base, "..", path)
    with open(full, "r", encoding="utf-8") as f:
        return f.read()

# ── 调用模型 ──────────────────────────────────────────

def call_llm(system_prompt: str, user_prompt: str) -> str:
    """调用 DeepSeek API 进行诊断"""
    import urllib.request
    import urllib.error

    payload = json.dumps({
        "model": MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.3,  # 低温度保证输出一致性
        "max_tokens": 2000,
    }).encode("utf-8")

    req = urllib.request.Request(API_URL, data=payload, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    })

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8") if e.fp else ""
        raise RuntimeError(f"API 调用失败 (HTTP {e.code}): {body}")

# ── 主流程 ────────────────────────────────────────────

def main():
    if not API_KEY:
        print("❌ 请设置环境变量: export DEEPSEEK_API_KEY='sk-xxx'")
        sys.exit(1)

    print("=" * 60)
    print("  Hermes 自适应学习助手 — 申论诊断 Demo")
    print("=" * 60)

    # 1. 加载资源
    print("\n📂 加载诊断 Skill ...")
    skill = load_file("skills/diagnosis.md")

    print("📂 加载模拟学生数据 ...")
    student_data = json.loads(load_file("demo/sample-student.json"))

    print(f"   ✅ 学生: {student_data['student_name']}")
    print(f"   ✅ 当前卡点: {student_data['current_checkpoint']}")
    print(f"   ✅ 作业记录: {len(student_data['submissions'])} 条")
    print(f"   ✅ 考试记录: {len(student_data['exam_results'])} 条")

    # 2. 构建诊断请求
    user_prompt = json.dumps({
        "student_name": student_data["student_name"],
        "current_checkpoint": student_data["current_checkpoint"],
        "learning_stage": student_data["learning_stage"],
        "submissions": student_data["submissions"],
        "exam_results": student_data["exam_results"],
    }, ensure_ascii=False, indent=2)

    # 3. 调用 AI
    print("\n🤖 正在调用 DeepSeek 进行智能诊断 ...")
    try:
        result_text = call_llm(skill, user_prompt)
    except RuntimeError as e:
        print(f"\n❌ {e}")
        sys.exit(1)

    # 4. 解析并展示结果
    print("\n" + "=" * 60)
    print("  📊 诊断报告")
    print("=" * 60)

    try:
        # 尝试提取 JSON（模型可能在 JSON 外包裹 markdown 代码块）
        text = result_text.strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()

        diagnosis = json.loads(text)
        d = diagnosis.get("diagnosis", {})
        lp = diagnosis.get("loss_point_analysis", [])
        rec = diagnosis.get("recommendations", {})

        print(f"\n🔍 主卡点: {d.get('primary_checkpoint', 'N/A')}")
        print(f"📈 当前正确率: {d.get('current_accuracy', 0)}% / 目标: {d.get('target_accuracy', 80)}% (差距 {d.get('gap', 0)}%)")

        print(f"\n📋 失分点分析:")
        for lp_item in lp:
            confidence_icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                lp_item.get("confidence", ""), "⚪"
            )
            print(f"   {confidence_icon} 失分点 {lp_item.get('loss_point_id', '?')}: {lp_item.get('description', '')}")
            print(f"      根因: {lp_item.get('root_cause', '')}")

        print(f"\n💡 建议:")
        print(f"   理论课: {', '.join(rec.get('theory_lessons', []))}")
        print(f"   实训: {', '.join(rec.get('practice_items', []))}")
        print(f"   预计: {rec.get('estimated_improvement_days', 'N/A')} 天提升 {rec.get('estimated_score_gain', 'N/A')}")

        print(f"\n📝 总结:")
        print(f"   {diagnosis.get('summary', 'N/A')}")

    except (json.JSONDecodeError, KeyError) as e:
        print(f"\n⚠️  JSON 解析失败，原始输出：")
        print(result_text[:1500])

    # 5. 保存结果
    output_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_path = os.path.join(output_dir, f"diagnosis_{timestamp}.json")
    raw_path = os.path.join(output_dir, f"diagnosis_{timestamp}_raw.txt")

    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(json.loads(text) if 'text' in dir() else {"raw": result_text},
                   f, ensure_ascii=False, indent=2)
    with open(raw_path, "w", encoding="utf-8") as f:
        f.write(result_text)

    print(f"\n💾 结果已保存:")
    print(f"   JSON: {result_path}")
    print(f"   原始: {raw_path}")
    print("\n✅ 诊断完成！")


if __name__ == "__main__":
    main()
