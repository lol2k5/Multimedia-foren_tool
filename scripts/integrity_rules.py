from misc import hash_check, find_box_pos, get_min_size, print_v
from hashlib import md5, sha1, sha256
from traceback import print_exc
from collections import defaultdict
from typing import Any


def check_integrity(file_path: str, metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Hàm tổng hợp số điểm từ luật liên quan tới tính toàn vẹn

    :param file_path: Đường dẫn đến file
    :type file_path: str
    :param metadata: Metadata của file đó
    :type metadata: defaultdict[str, defaultdict  |  list  |  str  |  int]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Tổng số điểm
    :rtype: int  
    """

    try:
        FINAL_SCORE = 0
        FINAL_SCORE += check_trak_integrity(metadata, checklist)
        FINAL_SCORE += check_moov_and_mdat_offset(file_path, checklist)
        FINAL_SCORE += is_fragment(metadata, checklist)
        FINAL_SCORE += check_box_min_size(metadata, checklist)
        # FINAL_SCORE += check_udta_size(metadata, checklist)

        return FINAL_SCORE

    except Exception:
        print_exc()
        return 0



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


def check_trak_integrity(metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Hàm kiểm tra tính toàn vẹn của các box trak
    
    :param metadata: metadata của file
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        TOTAL_SCORE = 0

        # Nếu chỉ có 1 box, kiểm tra nó luôn
        if not isinstance(metadata["moov"]["trak"], list):
            TOTAL_SCORE += check_trak_box(metadata["moov"]["trak"], checklist)

        # Nếu có nhiều hơn 1, lướt qua từng box trak
        else:
            # Làm tương tự như trên với từng box
            for trak_box in metadata["moov"]["trak"]:
                TOTAL_SCORE += check_trak_box(trak_box, checklist)

        return TOTAL_SCORE
    
    except Exception:
        print_exc()
        return 0


def check_trak_box(trak_box: defaultdict[Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra tính toàn vẹn của 1 box trak
    
    :param trak_box: box trak
    :type trak_box: defaultdict[Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0
        # Kiểm tra xem box đó có thực sự "đọc được" không
        # Để kiểm tra thì ta kiểm tra sự tồn tại của box stsz,
        # chứa kích thước của từng khung hình
        if "stsz" not in trak_box["mdia"]["minf"]["stbl"]:
            print_v("Không có box stsz?")
            SCORE += 1
            checklist["trak_integrity"]["no_stsz_box"][0] = True
        
        # Nếu thành công thì sang kiểm tra box mdia trong nó
        else:
            box_type = trak_box["mdia"]["hdlr"]["handler_type"]
            SCORE += check_mdia_integrity(trak_box["mdia"], box_type, checklist)

        return SCORE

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


def check_mdia_integrity(mdia_box: defaultdict[Any], box_type: str, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra tính toàn vẹn box mdia con trong box trak
    
    :param mdia_box: Box mdia đó
    :type mdia_box: defaultdict[Any]
    :param box_type: Loại box trak
    :type box_type: str
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0

        # Đầu tiên là kiểm tra sự tồn tại 3 hộp
        # mdhd, hdlr và minf
        if "mdhd" not in mdia_box:
            print_v("Không có box mdhd?")
            SCORE += 1
            checklist["integrity"]["trak_integrity"]["no_mdhd_box"][0] = True
        if "hdlr" not in mdia_box:
            print_v("Không có box hdlr?")
            SCORE += 1
            checklist["integrity"]["trak_integrity"]["no_hdlr_box"][0] = True
        if "minf" not in mdia_box:
            print_v("Không có box minf!!!")
            SCORE += 1
            checklist["integrity"]["trak_integrity"]["no_minf_box"][0] = True

        # Nếu minf có tồn tại thì tiếp tục kiểm tra nó  
        else:
            minf_box: defaultdict[Any] = mdia_box["minf"]

            # Phải có header (vmhd hoặc smhd tùy loại trak)
            header_to_check = {"vide": "vmhd", "soun": "smhd"}
            if header_to_check[box_type] not in minf_box:
                print_v(f"Track loại {box_type} bị thiếu tiêu đề bắt buộc trong minf!")
                SCORE += 1
                checklist["integrity"]["trak_integrity"]["no_vmhd_smhd_header"][0] = True 
            
            # Trong dinf phải có dref 
            if "dref" not in minf_box["dinf"]:
                print_v("Không có dref trong box dinf?")
                SCORE += 1
                checklist["integrity"]["trak_integrity"]["no_dref"][0] = True
            
            # Danh sách các box được liệt kê phải có trong stbl
            # Chúng là các bảng tra cứu
            box_to_check_1 = ["stsd", "stts", "stsc", "stsz"]
            box_to_check_2 = ["stco", "co64"]
            all_in_stbl = all(box in minf_box["stbl"] for box in box_to_check_1) and any(box in minf_box["stbl"] for box in box_to_check_2)
            if not all_in_stbl:
                print_v("Không tồn tại 1 hoặc nhiều trong các box stsd, stts, stsc, stsz, stco (co64)!")
                SCORE += 1
                checklist["integrity"]["trak_integrity"]["no_st-ist"][0] = True
            else:
                print_v("Các box stsd, stts, stsc, stsz, stco (co64) đều tồn tại")

        return SCORE

    except Exception:
        print_exc()
        return 0


def check_moov_and_mdat_offset(file_path: str, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra tính toàn giữa 2 box moov và mdat 
    thông qua kiểm tra vị trí của chúng 

    Nếu moov nằm trước mdat
    => Có dấu hiệu đóng gói lại
    
    :param file_path: Đường dẫn đến file cần kiểm tra
    :type file_path: str
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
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
            print_v("Có dấu hiệu của tái đóng gói")
            checklist["integrity"]["moov_and_mdat_pos"][0] = True
            return 1
        else:
            return 0


    except FileNotFoundError:
        print("Lỗi, không đọc được file")
        return 0

    except Exception:
        print_exc()
        return 0


def is_fragment(metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra fragment thông qua sự xuất hiện của box moof

    Trong cấu trúc file MP4 (ISO Base Media File Format), 
    dữ liệu video thường được chứa trong moov (cho file 
    thường) hoặc chia nhỏ ra các moof (cho file stream/fragmented MP4).
    
    :param metadata: Metadata của file
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """
    
    try:
        if "moof" in metadata:
            print_v("Phát hiện phân mảnh")
            checklist["integrity"]["is_fragment"][0] = True
            return 1
        
        return 0
    
    except Exception:
        return 0


def check_box_min_size(metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra xem các box có size nhỏ hơn size mà nó có thể có không
    
    :param metadata: Metadata lọc được qua hàm extract_mp4_metadata  
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0

        for key, value in metadata.items():
            # Kiểm tra kiểu dữ liệu
            # Nếu là list thì kiểm tra từng cái 1
            if isinstance(value, list):
                for item in value:
                    # Nếu nó là 1 box thì thực hiện kiểm tra
                    if isinstance(item, (defaultdict, list)):
                        if get_min_size(key) > item["size"]:
                            print_v(f"Phát hiện box {key} có độ lớn nhỏ hơn độ lớn min của loại này! ({item['size']} < {get_min_size(key)})")
                            SCORE += 1
                            checklist["integrity"]["lower_than_min_size"][0] = True
                        # else:
                        #     print(f"Box loại {key} an toàn")
                        SCORE += check_box_min_size(item, checklist)

            # Nếu là defaultdict thì thực hiện kiểm tra và gọi đệ quy
            elif isinstance(value, defaultdict) and value != None:
                if get_min_size(key) > value["size"]:
                    print_v(f"Phát hiện box {key} có độ lớn nhỏ hơn độ lớn min của loại này! ({value['size']} < {get_min_size(key)})")
                    SCORE += 1
                    checklist["integrity"]["lower_than_min_size"][0] = True
                # else:
                #     print(f"Box loại {key} an toàn")
                SCORE += check_box_min_size(value, checklist)
    
        return SCORE
    
    except Exception:
        print_exc()
        return 0
    

def check_udta_size(metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Check size các box udta
    
    :param metadata: Metadata lọc được qua hàm extract_mp4_metadata  
    :type metadata: defaultdict[str, defaultdict | list | str | int]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0

        if "udta" in metadata["moov"]:
            SCORE += if_udta_in_right_size(metadata["moov"]["udta"]["size"], checklist)

        for trak_box in metadata["moov"]["trak"]:
            if "udta" in trak_box:
                SCORE + if_udta_in_right_size(trak_box["udta"]["size"], checklist)

        return SCORE

    except Exception:
        print_exc()
        return 0


def if_udta_in_right_size(size: int, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Thực hiện kiểm tra size cho udta
    *Hiện tại bỏ, không dùng

    :param size: _description_
    :type size: int
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: _description_
    :rtype: int
    """

    try:
        print_v(f"Độ lớn của box udta: {size}")
        if 50 <= size <= 150:
            print_v("Size udta hợp lý, an toàn")
            return 0
        else:
            print("Size udta không hợp lý, có nghi vấn")
            checklist["integrity"]["weird_udta_size"][0] = True
            return 1
        
    except Exception:
        print_exc()
        return 0