    # A fresh official three-day bulletin can verify the date even if JSON has a gap.
    import datetime as dt88
    def bulletin88(issued):
        base=issued.date()
        days=[base+dt88.timedelta(days=i) for i in range(3)]
        header='             '+'       '.join(d.strftime('%b %d') for d in days)
        rows=[f'{i*3:02}-{((i+1)*3)%24:02}UT       '+('5.00 (G1)' if i==0 else '2.00')+'    3.67       2.67' for i in range(8)]
        return '\n'.join([':Product: 3-Day Forecast',issued.strftime(':Issued: %Y %b %d %H%M UTC'),'# Prepared by the U.S. Dept. of Commerce, NOAA, Space Weather Prediction Center','NOAA Kp index breakdown test','',header,*rows,'Rationale: test'])
    issue=dt88.datetime(2027,12,31,0,35,tzinfo=dt88.timezone.utc)
    fixture=bulletin88(issue)
    t=int((issue+dt88.timedelta(hours=3)).timestamp()*1000)
    parse88='([raw,date,now])=>parseNoaaText88(raw,date,now).kp'
    assert page.evaluate(parse88,[fixture,'2027-12-31',t])=='5'
    assert page.evaluate(parse88,[fixture,'2028-01-01',t])=='3.67'
    assert page.evaluate(parse88,[fixture,'2028-01-02',t])=='2.67'
    reject88='([raw,date,now])=>{try{parseNoaaText88(raw,date,now);return false}catch{return true}}'
    bads=[(fixture,'2028-01-03',t),(fixture,'2027-12-31',t+86400000),(fixture,'2027-12-31',t-4*3600000),(fixture.replace('06-09UT','06-08UT'),'2027-12-31',t),(fixture.replace('5.00 (G1)','15.00'),'2027-12-31',t),(fixture.replace('Jan 01','Jan 03'),'2027-12-31',t)]
    assert all(page.evaluate(reject88,list(v)) for v in bads)
    print('PASS NOAA text: dated, fresh, eight intervals, year rollover; rejects invalid/stale/future')
    liveissue=dt88.datetime.now(dt88.timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
    textfixture=bulletin88(liveissue)
    page3=b.new_page(timezone_id='Europe/Kyiv')
    def noaa_gap(r):
        if 'noaa-planetary-k-index-forecast.json' in r.request.url:
            return r.fulfill(status=200,body='[]',content_type='application/json',headers={'access-control-allow-origin':'*'})
        if '/text/3-day-forecast.txt' in r.request.url:
            return r.fulfill(status=200,body=textfixture,content_type='text/plain',headers={'access-control-allow-origin':'*'})
        return mock(r)
    page3.route('https://**/*',noaa_gap);page3.set_content((root/'index.html').read_text())
    result3=page3.evaluate('generateDailyBanner()')
    assert result3['otherSourcesReady'] and not result3['powerVerified'] and result3['powerOmitted'] and result3['sourceDiagnostics']['kp']['ok']
    assert 'UTC' in result3['sourceDiagnostics']['kp']['provider'] and page3.evaluate("Number(val('kp'))>0")
    print('PASS same-provider NOAA bulletin fallback; outage publication gate stays closed')
