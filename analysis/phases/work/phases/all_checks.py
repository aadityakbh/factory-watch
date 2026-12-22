"""Offline, portable checks of the enclosed evidence."""
import test_refinery,timing,test_strategy
import check,guard,update_check,growth,payback,blue_path,synthesis,blue_funding,oil,finish,research,practice_path
if __name__=='__main__':
    if not __debug__:raise SystemExit('Run without optimization so checks stay enabled.')
    check.check()
    guard.main()
    update_check.review()
    growth.review()
    payback.check()
    blue_path.check()
    synthesis.check()
    blue_funding.check()
    oil.check()
    finish.check()
    research.check()
    practice_path.check()
    test_refinery.check()
    timing.check()
    test_strategy.check()
    print('All fifteen groups passed.')
