from machine import Pin
from mango import EasyUART, SerialComm

# MXRC 資料通訊協定
# Package length: 20
# 0-2: cmd(3), 3-19: data(16), 20: check code(1) = '#'
# data: String(8) x 2
# MOT:搖桿值(XY)二組, SRV:舵機值或四個電機速度(S1-S4), LED:16組0/1,
# RGB:(NNRRGGBB)二組, USR: 16字元使用者自訂
    
uart = EasyUART(uart_num=0, tx_pin=28, rx_pin=29, baudrate=115200)

def mxrc_check_command(buf):
    try:
        data = buf.decode('utf-8').strip()
        cmd = data[0:3]
        chk = data[19:20]
        if chk == "#":                
            if cmd == "SPD" or cmd == "SRV" or cmd == "LED" or cmd == "RGB" or cmd == "USR":
                return True
        return False
    except Exception as e:
        print(e)
    return False

def mxrc_command_data(buf):
        cmd = ""
        payload = ""
        try:
            payload = buf.decode('utf-8').strip()
            cmd = payload[0:3]
            dat = payload[3:19]
            chk = payload[19:20]            
            return cmd, dat
        except Exception as e:
            print(e)
        return "", ""
    
def mxrc_extract_user(data):
    s1 = data[0:4]
    s2 = data[4:8]
    s3 = data[8:12]
    s4 = data[12:16]
    return int(s1),int(s2),int(s3),int(s4)

def uart_callback():
    buf = uart.read()
    if mxrc_check_command(buf):
        cmd, data = mxrc_command_data(buf)
        if cmd == "SPD":            
            s1,s2,s3,s4 = mxrc_extract_user(data)
            print(data)
            print(s1,s2,s3,s4)
        else:            
            pass

uart.set_irq_callback(uart_callback)
uart.irq_open()

    