"""Windows browser disconnects during cleanup must release the transport."""
import asyncio
import errno
import socket
import sys
import unittest
from unittest.mock import Mock

import winloop319


class Teardown(unittest.TestCase):
    def test_reset_is_only_normal_when_shutting_down_both_halves(self):
        s=Mock()
        safe=winloop319.Closing(s)
        s.shutdown.side_effect=ConnectionResetError(10054,'peer closed')
        safe.shutdown(socket.SHUT_RDWR)
        with self.assertRaises(ConnectionResetError):safe.shutdown(socket.SHUT_WR)
        s.recv.side_effect=ConnectionResetError(10054,'during read')
        with self.assertRaises(ConnectionResetError):safe.recv(10)
        s.shutdown.side_effect=OSError(errno.EACCES,'unexpected failure')
        with self.assertRaises(OSError):safe.shutdown(socket.SHUT_RDWR)

    @unittest.skipUnless(sys.platform=='win32' and sys.version_info[:2] in ((3,12),(3,13)),
                         'Windows 3.12/3.13 proactor')
    def test_actual_proactor_detach_and_protocol_callback(self):
        async def go():
            loop=asyncio.get_running_loop()
            errors=[]
            loop.set_exception_handler(lambda _,c:errors.append(c))
            class PeerReset(socket.socket):
                resets=0
                def shutdown(self,how):
                    self.resets+=1
                    raise ConnectionResetError(10054,'peer closed during shutdown')
            server=socket.socket()
            with server:
                server.bind(('127.0.0.1',0))
                server.listen()
                with socket.create_connection(server.getsockname()) as client:
                    conn,_=server.accept()
                    s=PeerReset(fileno=conn.detach())
                    s.setblocking(False)
                    protocol=Mock()
                    owner=Mock()
                    transport=loop._make_socket_transport(s,protocol,server=owner)
                    await asyncio.sleep(0)
                    protocol.connection_made.assert_called_once()
                    transport.close()
                    transport.close()
                    await asyncio.sleep(0)
                    await asyncio.sleep(0)
                    protocol.connection_lost.assert_called_once_with(None)
                    self.assertEqual(s.fileno(),-1)
                    self.assertEqual(s.resets,1)
                    owner._detach.assert_called_once()
                    self.assertFalse(errors,errors)
                    self.assertTrue(transport.is_closing())
        winloop319.run(go())
