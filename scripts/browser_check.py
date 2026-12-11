"""Browser acceptance checks against actual local datasets; uses installed Chrome."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
ACCOUNTS=['all','saaq','sante-quebec','mcn','gov-nl','nl-health']
TABS=['Territory overview','Opportunity radar','Renewal calendar','Open RFXs','Technology footprint','Contract awards','Supplier activity','Advisory signals','Spending analysis','Needs review','Sources & coverage']
errors=[];artifacts=ROOT/'artifacts';artifacts.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
    page=browser.new_page(viewport={'width':1512,'height':1100},device_scale_factor=1)
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.goto('http://127.0.0.1:8000',wait_until='networkidle')
    page.locator('#connection').filter(has_text='Connected').wait_for()
    assert page.locator('.kpi').count()==4
    page.screenshot(path=str(artifacts/'dashboard-desktop.png'),full_page=True)
    for account in ACCOUNTS:
        page.locator('#accounts [data-account="'+account+'"]').click()
        for tab in TABS:
            page.locator('#tabs [data-tab="'+tab+'"]').click()
            assert page.locator('#view-title').inner_text()==tab
            assert page.locator('#accounts [data-account="'+account+'"]').get_attribute('aria-pressed')=='true'
            assert page.locator('#view').inner_text().strip()
    page.locator('#accounts [data-account="saaq"]').click()
    page.locator('#tabs [data-tab="Advisory signals"]').click()
    page.locator('input[data-filter="keyword"]').fill('indépendant')
    page.wait_for_timeout(350)
    page.locator('#view [data-record]').first.click()
    assert 'GARTNER' in page.locator('#detail-content').inner_text()
    assert 'Advisory / assessment' in page.locator('#detail-content').inner_text()
    page.locator('#close-dialog').click()
    page.locator('#accounts [data-account="all"]').click()
    page.locator('#tabs [data-tab="Needs review"]').click()
    page.locator('input[data-filter="keyword"]').fill('')
    page.wait_for_timeout(350)
    page.locator('#view [data-record]').first.click()
    id=page.locator('#view [data-record]').first.get_attribute('data-record')
    page.select_option('select[name="solutionAreas"]',['Human capital management'])
    page.locator('[data-review="include"]').click()
    page.locator('#details').wait_for(state='hidden')
    page.reload(wait_until='networkidle')
    reviews=page.evaluate("async()=>await (await import('./reviews.mjs')).readReviews()")
    assert reviews[id]['decision']=='include'
    page.evaluate("async id=>await (await import('./reviews.mjs')).writeReview({id,decision:'reset'})",id)
    backup={'schemaVersion':1,'reviews':reviews}
    page.evaluate("async backup=>await (await import('./reviews.mjs')).importReviews(backup)",backup)
    assert page.evaluate("async()=>await (await import('./reviews.mjs')).readReviews()")[id]['decision']=='include'
    page.evaluate("async id=>await (await import('./reviews.mjs')).writeReview({id,decision:'reset'})",id)
    page.reload(wait_until='networkidle')
    page.locator('#tabs [data-tab="Opportunity radar"]').click()
    assert page.locator('.signal').count()>=5
    page.screenshot(path=str(artifacts/'opportunity-radar.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#tabs [data-tab="Territory overview"]').click()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth + 1')
    page.screenshot(path=str(artifacts/'dashboard-mobile.png'),full_page=True)
    assert not errors,errors
    browser.close()
print('Passed 66 account/tab combinations, real Gartner details, IndexedDB persistence, review backup/import, strategic cards, mobile width and JavaScript error checks.')
