'''dyn文件处理模块，可用于dyn与zip的互相转换
'''

__all__ = ["encode", "decode", "zip2dyn", "convert_chunk"]
import sys
import os
import shutil
import zipfile
from pathlib import Path
from operator import itemgetter

def encode(input_filename, output_filename = None):
    ''' zip转dyn '''
    pin = Path(input_filename)
    pout = pin.with_suffix(".dyn") if output_filename is None else Path(output_filename)
    convert(pin.open("rb"), pout.open("wb"), "ENCODE")

def decode(input_filename, output_filename = None):
    ''' dyn转zip '''
    pin = Path(input_filename)
    pout = pin.with_suffix(".zip") if output_filename is None else Path(output_filename)

    if pin.open("rb").read(4) == b"PK\x03\x04":
        print("没加密, 就后缀名变了一下")
        if not pout.exists():
            shutil.copy(pin, pout)
        return

    convert(pin.open("rb"), pout.open("wb"), "DECODE")

def zip2dyn(zippath):
    '''将普通的饥荒动画包转换为dyn文件和zip文件
    dyn文件包含 *.tex
    zip文件包含 *.bin
    '''
    zippath = str(zippath)
    output_dirname = Path(os.path.splitext(zippath)[0] + "_dynamic")
    basename = os.path.basename(zippath)
    if not os.path.exists(output_dirname):
        os.mkdir(output_dirname)

    f1 = zipfile.ZipFile(output_dirname / basename, "w")
    f2 = zipfile.ZipFile(output_dirname / ("DYN_" + basename), "w")
    with zipfile.ZipFile(zippath, "r") as f:
        for name in f.namelist():
            (f2 if name.endswith(".tex") else f1).\
            writestr(name, f.open(name, "r").read(), compress_type = zipfile.ZIP_DEFLATED)

    f1.close()
    f2.close()

    encode(output_dirname / ("DYN_" + basename), output_dirname / Path(basename).with_suffix(".dyn"))
    os.remove(output_dirname / ("DYN_" + basename))

# XOR key and shuffle index arrays for decryption.
CHUNK_SIZE = 8
key = bytearray([(0x8D + i) for i in range(CHUNK_SIZE)])
getter_decode = itemgetter(5, 3, 6, 7, 4, 2, 0, 1)
getter_encode = itemgetter(6, 7, 5, 1, 4, 0, 2, 3)

def convert_chunk(chunk: bytes, method = "DECODE")->bytes:
    if len(chunk) == CHUNK_SIZE:
        if method == "DECODE":
            return bytes([v ^ key[i] for i,v in enumerate(getter_decode(chunk))])
        else:
            return bytes(getter_encode([v ^ key[i] for i,v in enumerate(chunk)]))
    else:
        return chunk

def convert(input_file, output_file, method = "DECODE"):
    while True:
        chunk = input_file.read(CHUNK_SIZE)
        if not chunk:
            break
        elif len(chunk) < CHUNK_SIZE and method == "ENCODE":
            output_file.write(convert_chunk(chunk.ljust(CHUNK_SIZE, b'\x00'), method))
            output_file.write(convert_chunk(  b"".ljust(CHUNK_SIZE, b'\x00'), method))
            return

        output_file.write(convert_chunk(chunk, method))
    
    # Fix starts here, replaces last CHUNK with original file.
    # changes done by /u/HostilePride
    
    input_file.seek(-CHUNK_SIZE, 2) # Seek from end of file (2) -CHUNK_SIZE (-8)
    last_chunk = input_file.read(CHUNK_SIZE) #Read original chunk
    
    output_file.seek(-CHUNK_SIZE, 2) #Seek to the same part of output file
    output_file.write(last_chunk) #Write the original chunk to the output.
    output_file.truncate() #Truncate the remainder of the file.


def convert(input_file, output_file, method = "DECODE"):
    ''' 老王修复版，注意该转换函数会破坏压缩文件注释区，部分解压程序可能会报错 '''
    while True:
        chunk = input_file.read(CHUNK_SIZE)
        if not chunk:
            break
        elif len(chunk) < CHUNK_SIZE and method == "ENCODE":
            output_file.write(convert_chunk(chunk.ljust(CHUNK_SIZE, b'\x00'), method))
            output_file.write(convert_chunk(  b"".ljust(CHUNK_SIZE, b'\x00'), method))
            return
        elif len(chunk) < CHUNK_SIZE and method == "DECODE":
            output_file.write(convert_chunk(chunk.ljust(CHUNK_SIZE, b'\x00'), method))
            return

        output_file.write(convert_chunk(chunk, method))
    
    # Fix starts here, replaces last CHUNK with original file.
    # changes done by /u/HostilePride
    
    input_file.seek(-CHUNK_SIZE, 2) # Seek from end of file (2) -CHUNK_SIZE (-8)
    last_chunk = input_file.read(CHUNK_SIZE) #Read original chunk
    
    output_file.seek(-CHUNK_SIZE, 2) #Seek to the same part of output file
    output_file.write(last_chunk) #Write the original chunk to the output.
    output_file.truncate() #Truncate the remainder of the file.


if __name__ == '__main__':
    helpstr = \
    "饥荒联机版 dyn文件小工具\n"\
    "1. zip -> dyn: python3 {0} encode <zip文件路径> [<dyn文件路径>]\n"\
    "2. dyn -> zip: python3 {0} decode <dyn文件路径> [<zip文件路径>]\n"\
    .format(sys.argv[0])

    if len(sys.argv) < 3:
        print(helpstr)
        sys.exit(0)

    method = sys.argv[1]
    input_filename = sys.argv[2]
    output_filename = sys.argv[3] if len(sys.argv) > 3 else None 

    if method == "decode":
        decode(input_filename, output_filename)
    elif method == "encode":
        encode(input_filename, output_filename)
    elif method == "help":
        print(helpstr)
        sys.exit(0)
    else:
        print("无效的参数! 请选择 encode 或 decode。\n输入 python3 {} help 查看使用说明".format(sys.argv[0]))
        sys.exit(1)

    print("Done.")

