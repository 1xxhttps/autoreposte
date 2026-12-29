def render_daily_report(db):
    s = db.daily_stats()
    rate = "—" if s["win_rate"] is None else f'{s["win_rate"]:.1f}%'
    return ("📊 گزارش امروز\n\n"
            f'کل پست‌ها: {s["total"]}\n'
            f'برد تأییدشده: {s["wins"]}\n'
            f'باخت تأییدشده: {s["losses"]}\n'
            f'نامشخص: {s["unknown"]}\n'
            f'وین‌ریت نتایج برد/باخت ثبت‌شده: {rate}')
