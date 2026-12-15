"""Explicitly opt-in only. Send a synthetic prompt and a generated geometric image."""
import io
import os
from PIL import Image, ImageDraw
from services.api.providers import config, generate


def run():
    provider=os.getenv("TRACE_QUALITY_PROVIDER","")
    if provider not in ("local","free") or not config(provider):
        print("BLOCKED: no explicitly selected, configured test provider")
        return
    if os.getenv("TRACE_QUALITY_CONSENT")!="synthetic-only":
        print("BLOCKED: missing synthetic test consent")
        return
    im=Image.new("RGB",(400,300),"white")
    draw=ImageDraw.Draw(im)
    draw.rectangle((50,60,175,185),fill="red")
    draw.ellipse((230,60,355,185),fill="blue")
    buf=io.BytesIO()
    im.save(buf,"JPEG")
    sources=["我用紙卡測試圖形分類，第一次把顏色和形狀混在一起。我改成先比較形狀，再比較顏色。"]
    _,text=generate(config(provider),sources,[],["問題","解決方法"])
    assert any("形狀" in p["text"] for p in text["paragraphs"])
    print("PASS: text model and grounded JSON")
    _,proposal=generate(config(provider,True),sources,[buf.getvalue()],["問題","解決方法"])
    observations=" ".join(proposal["observations"])
    assert "紅" in observations and "藍" in observations and "圓" in observations
    assert all(p["quote"] in sources[0] and "獎" not in p["text"] for p in proposal["paragraphs"])
    assert any("形狀" in p["text"] for p in proposal["paragraphs"])
    print("PASS: synthetic image, Traditional Chinese narrative, source quotation")


if __name__=="__main__":
    from trace_control import load_services
    load_services()
    run()

