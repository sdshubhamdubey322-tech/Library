from rest_framework.throttling import UserRateThrottle

class BorrowPerDayThrottle(UserRateThrottle):
    scope = 'borrow_per_day'
