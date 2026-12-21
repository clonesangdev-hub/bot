class ZaloAPIException(Exception):
    pass
class LoginMethodNotSupport(ZaloAPIException):
	def __init__(self, message=None):
		self.message = message
		super().__init__(message)
class ZaloLoginError(ZaloAPIException):
	def __init__(self, message=None):
		self.message = message
		super().__init__(message)
class ZaloUserError(ZaloAPIException):
	def __init__(self, message=None):
		self.message = message
		super().__init__(message)
class EncodePayloadError(ZaloAPIException):
	def __init__(self, message=None):
		self.message = message
		super().__init__(message)
class DecodePayloadError(ZaloAPIException):
	def __init__(self, message=None):
		self.message = message
		super().__init__(message)