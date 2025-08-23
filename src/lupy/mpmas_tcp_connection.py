# Echo server program
import socket
import os
import time
import sys
MSGLEN = 1024

class MpmasTcpConnection():
    def __init__(self, host, port, is_server=0, call_back_print=None):
        self.server = None
        self.connectionId = None
        self.socketIn     = None
        self.sleepTimeValue = 0.5
        self.py3 = True if sys.version_info >= (3, 0) else False

        if call_back_print:
            self.call_back_print = call_back_print
        else:
            self.call_back_print = self.local_print
    
        self.hostString = host
        self.port = port
        
        if is_server: # if acting as server
            self.setupTcpServer()
            
        else: # if acting as client
            self.connectToServer()

    def local_print(self, msg):
        print(msg)
        
    def setupTcpServer(self):
        self.call_back_print( "Hi I'm the server my Name is: {0} ".format(socket.gethostname()))
        self.socketIn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        self.socketIn.bind((self.hostString, self.port))
        self.socketIn.listen(1)
    
    def connectToServer(self):
        if self.connectionId:
            raise socket.error("Error in <connectToServer>: Previous connection not closed\n")


        self.connectionId = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if not self.connectionId:
            raise socket.error("ERROR opening socket")
        
        self.server = socket.gethostbyname(self.hostString)
        if not self.server:
            raise socket.error("ERROR, no such host\n")

        try:
            self.connectionId.connect((self.server, self.port))
            time.sleep(self.sleepTimeValue)
            self.call_back_print( "connected  {0}".format("to Server"))
        except(socket.error) as e:    
            print("ERROR connecting {0}".format(e))
#             self.call_back_print( "ERROR connecting {0}".format(e))
            self.connectionId = None
            raise e
            
    def waitForConnection(self):
        self.call_back_print( "wait for connection ....")
        conn, addr = self.socketIn.accept()
        self.call_back_print( 'Connected by {0} - {1}'.format(addr, conn))
        self.connectionId = conn
    
    def shutDownServer (self):
#         self.socketIn.shutdown(socket.SHUT_WR)
        try:
            self.socketIn.close()
            self.socketIn = None
        except AttributeError:
            pass
        
    def closeConnection(self):
        if self.connectionId:
            self.connectionId.shutdown(socket.SHUT_WR)
            self.connectionId.close()
            self.connectionId = None
################################################################
################################################################
################################################################
    def sendMessage(self, message, null_terminated = 1):
        if not self.connectionId:
            raise socket.error("Send Message .. No Connection")
        #self.call_back_print("MPMAS connection: sending message {0} [{1} {2}]".format(message, null_terminated, message.endswith('\x00')))
        if null_terminated == 1: #and not message.endswith('\x00')
            message = message + '\x00'
        
        if self.py3 and type(message) == str:
            message = message.encode('utf-8')
        
        total_length = len(message)
        
        totalsent = 0
        try:
            while totalsent < total_length:
                sent = self.connectionId.send(message[totalsent:])
                if sent == 0:
                    raise socket.error("socket connection broken")
                totalsent = totalsent + sent
        except socket.error as e:
            raise socket.error("socket connection broken or not established ... {0}".format(e))
        
    def waitForMessage(self):
        if not self.connectionId:
            raise socket.error("MPMAS connection: Error in waitForMessage(); No connection established!\n")

        chunks = []
        while True:
            chunk = self.connectionId.recv(MSGLEN)
#            self.call_back_print("MPMAS connection: received: {0} bytes".format(len(chunk)))
#            self.call_back_print("MPMAS final character is NULL? --> {0}".format(chunk.endswith('\x00')))
            if not chunk:
                break
            chunks.append(chunk)
#	    Troost 200420 fixed
#	    before:
#            if len(chunk) < MSGLEN and chunk.endswith('\x00'): # yes it is a message or the end of the file !? 
# 	     Comment: must be <= otherwise we'll get stuck if \0 is the last character landing exactly atthe end of 1024 bytes
#	     but if <= then first part is meanningless --> message can't be longer than buffer (see recv above)
#	     now:

            if self.py3:
                if chunk.endswith(b'\x00'): # yes it is a message or the end of the file !?
                    break
            else:
                if chunk.endswith('\x00'): # yes it is a message or the end of the file !?
                    break
#            self.call_back_print("MPMAS connection: loop again!")

        if self.py3:
            ret = b''.join(chunks)
            return ret.decode('utf-8')
        else:
            return ''.join(chunks)


    def expectMessage(self, expectedMessage):
        self.call_back_print("MPMAS connection: expecting message {}".format(expectedMessage))
        message = self.waitForMessage()
        self.call_back_print("MPMAS connection: message received {}".format(message))
        if message != (expectedMessage + '\x00' ): #
            self.call_back_print("Sorry an ERROR occurred in the Server/Client communication:")
            e = "Expected: {0}, Got: \"{1}\"".format(expectedMessage,  message)
            raise socket.error(e)
    
    def fakeSendASCIIMap(self):
        self.call_back_print("fake SEND Map START")
        self.sendMessage("MAPSTART")
        time.sleep(self.sleepTimeValue)
        self.expectMessage("MAPSTART_OK")
        time.sleep(self.sleepTimeValue)
        self.sendMessage('NOP', 0)
        self.sendMessage('\x00', 0)
        time.sleep(self.sleepTimeValue)
        self.expectMessage("MAPEND_OK")
        time.sleep(self.sleepTimeValue)
        self.call_back_print("fake SEND Map END")
        
    def fakeReceiveASCIIMap(self):
        self.call_back_print("fake RECEIVE Map START")
        m = ""
        self.expectMessage("MAPSTART")
        time.sleep(self.sleepTimeValue)
        self.sendMessage("MAPSTART_OK")
        m = self.waitForMessage()
        time.sleep(self.sleepTimeValue)
        self.sendMessage("MAPEND_OK")
        time.sleep(self.sleepTimeValue)
        self.call_back_print("fake RECEIVE Map END")
        return m
    
    def sendAsciiMap(self, raster_2D_map):
        time.sleep(self.sleepTimeValue)
        self.sendMessage("MAPSTART")
        time.sleep(self.sleepTimeValue)
        self.expectMessage("MAPSTART OK")
        self.call_back_print("sendAsciiMap {0}".format(os.path.join(os.getcwd(),  raster_2D_map)))
        with open(raster_2D_map, 'r') as outMap:
            l = outMap.read(MSGLEN)
            while (l):
                self.sendMessage(l, 0)
#                 self.call_back_print("sendMap {}".format(len(l)))
                l = outMap.read(MSGLEN)
                
        self.sendMessage('\x00', 0)
        time.sleep(self.sleepTimeValue)
#         self.call_back_print("sendMap {}".format("ENDE"))
#         time.sleep(self.sleepTimeValue)
        self.expectMessage("MAPEND OK")

    def validate2DMap(self, a_map):
        return True
    
    
    def sendTable(self, a_table):
        self.sendMessage("TABLESTART")
        self.expectMessage("TABLESTART OK")
        
#         with open(a_table, 'r') as outTable:
#             l = outTable.read(MSGLEN)
#             while (l):
#                 self.sendMessage(l, 0)
#                 l = outTable.read(MSGLEN)
#                 
        self.sendMessage(a_table)
        
        time.sleep(self.sleepTimeValue)
#         self.call_back_print("sendMap {}".format("ENDE"))
#         time.sleep(self.sleepTimeValue)
        self.expectMessage("TABLEEND OK")
    
    def receiveTable(self):
        self.expectMessage("TABLESTART")
        self.sendMessage("TABLESTART OK")  
        a_table = self.waitForMessage()      
        
        if self.validateTable(a_table):
            self.sendMessage("TABLEEND OK")
            return a_table
        else:
            self.sendMessage("TABLEEND NOT OK")
            raise ValueError("Table is not OK....")
        
    def validateTable(self, a_table):
        return True    
        
        
    def receiveAsciiMap(self):
        self.expectMessage("MAPSTART")
        self.sendMessage("MAPSTART OK")
        a_raster_2D_map = self.waitForMessage()

        if a_raster_2D_map.endswith('\x00'):
            a_raster_2D_map = a_raster_2D_map[:-1]
        
#         self.call_back_print("Size received: {0}".format(len(a_raster_2D_map)))
        if self.validate2DMap(a_raster_2D_map):
            self.sendMessage("MAPEND OK")
            return a_raster_2D_map
        else:
            self.sendMessage("MAPEND FAILED")
            raise ValueError("2D map is not a 2D map ...")

