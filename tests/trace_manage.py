"""Isolated management UI checks. Invoked by trace_web_flow.py --management."""
from zipfile import ZipFile


def check_management(page,fill):
    def hit(role,label):
        page.get_by_role(role,name=label).filter(visible=True).first.click(timeout=4000)
        page.wait_for_timeout(500)

    def add(label):
        page.get_by_role('group',name=label).get_by_role('button').first.click(timeout=4000)
        page.wait_for_timeout(500)

    def save():
        hit('button','儲存')
        page.wait_for_timeout(450)

    def remove():
        hit('button','刪除')
        page.get_by_role('button',name='刪除',exact=True).last.click()
        page.wait_for_timeout(700)

    def snapshot():
        return page.locator('body').aria_snapshot()

    try:
        add('進行中的專案')
        fill('標題','實作小組')
        fill('說明','測試專題')
        save()
        assert '實作小組' in snapshot()
        add('今日任務')
        fill('標題','檢查進度')
        save()
        hit('button','檢查進度')
        fill('標題','更新')
        save()
        hit('button','檢查進度更新')
        remove()
        assert '檢查進度更新' not in snapshot()
        print('PROJECT EVENT PASS')
        hit('tab','個人')
        hit('button','個人資料')
        fill('暱稱','驗收學生')
        fill('學校','測試學校')
        fill('年級','高二')
        fill('興趣','智慧科技')
        save()
        assert '驗收學生' in snapshot()
        hit('tab','探索')
        assert '依興趣推薦' in snapshot()
        for kind,term in [('營隊','長庚大學'),('研習','企劃撰寫'),('競賽','競賽')]:
            page.locator(f'[aria-label="{kind}"]').first.click(timeout=4500)
            page.wait_for_timeout(550)
            assert term in snapshot()
        hit('tab','個人')
        hit('switch','深色模式')
        page.screenshot(path='.ai_cache/dark.png')
        hit('switch','深色模式')
        add('升學目標')
        fill('目標大學','測試大學')
        fill('科系','資訊系')
        fill('管道','測試管道')
        fill('招生年度','2027')
        save()
        assert '測試大學' in snapshot()
        with page.expect_download() as download:
            hit('button','備份個人資料')
        download.value.save_as('.ai_cache/management.zip')
        with ZipFile('.ai_cache/management.zip') as z:
            assert '測試大學' in z.read('trace.json').decode()
        hit('button','刪除本機帳號與資料')
        hit('button','確認永久刪除')
        page.get_by_role('button',name='登入',exact=True).wait_for()
        print('MANAGEMENT PASS')
    except Exception:
        print(snapshot()[:1000])
        raise

