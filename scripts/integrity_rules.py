from misc import hash_check, find_box_pos
from hashlib import md5, sha1, sha256
from traceback import print_exc
from collections import defaultdict
from typing import Any


def md5_check(file_path: str) -> str | None:
    """
    Tính mã băm md5 của 1 file
    
    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: Mã băm tương ứng
    :rtype: str | None
    """

    try:
        return hash_check(file_path, md5)
    except Exception:
        print_exc()
        return None


def sha1_check(file_path: str) -> str | None:
    """
    Tính mã băm sha1 của 1 file
    
    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: Mã băm tương ứng
    :rtype: str | None
    """

    try:
        return hash_check(file_path, sha1)
    except Exception:
        print_exc()
        return None


def sha256_check(file_path: str) -> str | None:
    """
    Tính mã băm sha256 của 1 file
    
    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: Mã băm tương ứng
    :rtype: str | None
    """

    try:
        return hash_check(file_path, sha256)
    except Exception:
        print_exc()
        return None


def check_trak_integrity(metadata: defaultdict[str, defaultdict | list | str | int]) -> int:
    """
    Hàm kiểm tra tính toàn vẹn của trak
    
    :param metadata: metadata của file
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        TOTAL_SCORE = 0

        # Lướt qua từng box trak
        for trak_box in metadata["moov"]["trak"]:
            # Thay vì kiểm tra số lượng, kiểm tra xem box đó
            # xem có thực sự "đọc được" không
            # Để kiểm tra thì ta kiểm tra sự tồn tại của box stsz,
            # chứa kích thước của từng khung hình
            if "stsz" not in trak_box["mdia"]["minf"]["stbl"]:
                print("")
                TOTAL_SCORE += 1
            
            # Nếu thành công thì sang kiểm tra box mdia trong nó
            else:
                box_type = trak_box["mdia"]["hdlr"]["handler_type"]
                TOTAL_SCORE += check_mdia_integrity(trak_box["mdia"], box_type)

            

        return TOTAL_SCORE
    except Exception:
        print_exc()
        return 0


def traks_quantity(metadata: defaultdict[str, defaultdict | list | str | int]) -> int:
    """
    Trả về số lượng box trak có trong file, đang có 1 chút ý kiến nên tạm thời
    chưa động tới
    
    :param metadata: metadata của file
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :return: số lương box trak
    :rtype: int
    """

    try:
        return len(metadata["moov"]["trak"])
    except Exception:
        print_exc()
        return 0


def check_mdia_integrity(mdia_box: defaultdict[Any], box_type: str) -> int:
    """
    Kiểm tra tính toàn vẹn box mdia con trong box trak
    
    :param mdia_box: Box mdia đó
    :type mdia_box: defaultdict[Any]
    :param box_type: Loại box trak
    :type box_type: str
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0

        # Đầu tiên là kiểm tra sự tồn tại 3 hộp
        # mdhd, hdlr và minf
        if "mdhd" not in mdia_box:
            print("")
            SCORE += 1
        if "hdlr" not in mdia_box:
            print("")
            SCORE += 1
        if "minf" not in mdia_box:
            print("")
            SCORE += 1

        # Nếu minf có tồn tại thì tiếp tục kiểm tra nó  
        else:
            minf_box: defaultdict[Any] = mdia_box["minf"]

            # Phải có header (vmhd hoặc smhd tùy loại trak)
            header_to_check = {"vide": "vmhd", "soun": "smhd"}
            if header_to_check[box_type] not in minf_box:
                print("")
                SCORE += 1
            
            # Trong dinf phải có dref 
            if "dref" not in minf_box["dinf"]:
                print("")
                SCORE += 1
            
            # Danh sách các box được liệt kê phải có trong stbl
            # Chúng là các bảng tra cứu
            box_to_check = ["stsd", "stts", "stsc", "stsz", "stco"]
            all_in_stbl = all(box in minf_box["stbl"] for box in box_to_check)
            if not all_in_stbl:
                print("")
                SCORE += 1

        return SCORE
    except Exception:
        print_exc()
        return 0


def check_moov_and_mdat_offset(file_path: str) -> int:
    """
    Kiểm tra tính toàn giữa 2 box moov và mdat 
    thông qua kiểm tra vị trí của chúng 

    Nếu moov nằm trước mdat
    => Có dấu hiệu đóng gói lại
    
    :param file_path: Đường dẫn đến file cần kiểm tra
    :type file_path: str
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        # Kiểm tra xem đọc được file không
        with open(file_path, "r") as f:
            pass

        # Tìm vị trí của cả 2
        moov_offset = find_box_pos(file_path, "moov")
        moov_pos = moov_offset[0] + moov_offset[1] - 4
        mdat_offset = find_box_pos(file_path, "mdat")
        mdat_pos = mdat_offset[0] + mdat_offset[1] - 4

        # Nếu moov nằm trước mdat
        # => Có dấu hiệu đóng gói lại
        if moov_pos < mdat_pos:
            print("Có dấu hiệu của tái đóng gói")
            return 1
        else:
            return 0


    except FileNotFoundError:
        print("Lỗi, không đọc được file")
        return 0

    except Exception:
        print_exc()
        return 0
