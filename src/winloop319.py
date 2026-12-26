"""Keep socket teardown on Windows from losing the server's detach callback.

Python 3.12's proactor calls shutdown before close/detach. A browser that has
already reset its own socket can make shutdown raise at just this point.
Keep the change local to Mesh's event loop and to final socket disposal.
"""
import asyncio
import errno
import socket
import sys

class Closing:
    def __init__(self,sock):
        self.raw=sock

    def __getattr__(self,name):
        return getattr(self.raw,name)

    def shutdown(self,how):
        if how!=socket.SHUT_RDWR:return self.raw.shutdown(how)
        try:self.raw.shutdown(how)
        except ConnectionError:pass  # A reset peer has already closed.
        except OSError as exc:
            if exc.errno!=errno.ENOTCONN:raise

def factory():
    if sys.platform!='win32' or sys.version_info[:2] not in ((3,12),(3,13)):
        return asyncio.new_event_loop()
    from asyncio.proactor_events import _ProactorSocketTransport

    class Transport(_ProactorSocketTransport):
        def _call_connection_lost(self,exc):
            if self._called_connection_lost:return
            original=self._sock
            self._sock=Closing(original)
            try:return super()._call_connection_lost(exc)
            finally:
                if self._sock is not None:self._sock=original

    class Loop(asyncio.ProactorEventLoop):
        def _make_socket_transport(self,sock,protocol,waiter=None,extra=None,server=None):
            return Transport(self,sock,protocol,waiter,extra,server)

    return Loop()

def run(work):
    if sys.platform=='win32' and sys.version_info[:2] in ((3,12),(3,13)):
        return asyncio.run(work,loop_factory=factory)
    return asyncio.run(work)
