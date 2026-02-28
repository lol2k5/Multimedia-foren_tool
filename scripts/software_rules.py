from misc import print_v
from typing import Any
from traceback import print_exc
from re import findall
from timezonefinder import TimezoneFinder
from datetime import datetime
from pytz import timezone


def check_software_tool(exiftool_metadata: dict[str, Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Tổng hợp các luật kiểm tra liên quan đến phần mềm

    :param exiftool_metadata: Metadata lấy bằng exiftool
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        FINAL_SCORE = 0

        if checklist["time_consistency"]["no_time"][0]:
            pass
        else:
            if have_GPS(exiftool_metadata):
                FINAL_SCORE += check_timezone_difference(exiftool_metadata, checklist)
            else:
                FINAL_SCORE += 1
                checklist["software"]["no_GPS"][0] = True

        FINAL_SCORE += check_major_brand(exiftool_metadata, checklist)
        FINAL_SCORE += check_compatible_brands(exiftool_metadata, checklist)
        FINAL_SCORE += check_for_encoder(exiftool_metadata, checklist)
        FINAL_SCORE += check_mvhd_timescale(exiftool_metadata["TimeScale"], checklist)
        FINAL_SCORE += check_media_language(exiftool_metadata, checklist)
        FINAL_SCORE += check_fps(exiftool_metadata, checklist)

        return FINAL_SCORE
    
    except Exception:
        print_exc()
        return 0


def have_GPS(exiftool_metadata: dict[str, Any]) -> bool:
    """
    Kiểm tra xem có tồn tại metadata liên quan đến GPS không

    :param exiftool_metadata: Metadata lấy bằng exiftool
    :type exiftool_metadata: dict[str, Any]
    :return: Có GPS hay không
    :rtype: bool
    """

    try:
        # 1 số metadata liên quan đến GPS exiftool lọc được
        GPS_related_keys = ["GPSCoordinates", "GPSLatitude", "GPSLongitude", "GPSPosition"]
        # Kiểm tra sự vắng mặt của chúng
        check_absent_GPS_metadata = [key not in exiftool_metadata for key in GPS_related_keys]

        # Thực hiện kiểm tra
        if all(check_absent_GPS_metadata):
            print_v("Video được tải từ trên mạng về hoặc bị chỉnh sửa loại bỏ metadata về GPS")
            return False
        elif any(check_absent_GPS_metadata):
            print_v("1 số metadata liên quan đến GPS không xuất hiện")
            return True
        else:
            return True

    except Exception:
        print_exc()
        return False
    

def check_timezone_difference(exiftool_metadata: dict[str, Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra sự khác nhau về timezone tính từ GPS và lấy từ CreateDate

    :param exiftool_metadata: Metadata lấy từ exiftool
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0 
        # Thực hiện lấy timezone từ các trường liên quan
        timezone_from_GPS = caculate_timezone_through_GPS(exiftool_metadata)
        timezone_from_CreateDates = extract_timezone_from_CreateDates(exiftool_metadata)

        # Kiểm tra xem có đủ điều kiện so sánh không
        if timezone_from_GPS == None or timezone_from_CreateDates == None:
            return 0

        # Thực hiện so sánh
        if timezone_from_GPS == timezone_from_CreateDates[0]:
            print_v("Không có sự khác biệt!")
        else:
            print_v("Có sự khác biệt giữa timezone từ GPS và CreateDate!")
            print_v(f"Chênh lệch: {abs(timezone_from_CreateDates[0] - timezone_from_GPS)}")
            SCORE += 1
            checklist["software"]["timezone"][0] = True

        
        if timezone_from_GPS == timezone_from_CreateDates[1]:
            print_v("Không có sự khác biệt!")
        else:
            print_v("Có sự khác biệt giữa timezone từ GPS và TrackCreateDate!")
            print_v(f"Chênh lệch: {abs(timezone_from_CreateDates[1] - timezone_from_GPS)}")
            SCORE += 1
            checklist["software"]["timezone"][0] = True

        if timezone_from_GPS == timezone_from_CreateDates[2]:
            print_v("Không có sự khác biệt!")
        else:
            print_v("Có sự khác biệt giữa timezone từ GPS và MediaCreateDate!")
            print_v(f"Chênh lệch: {abs(timezone_from_CreateDates[2] - timezone_from_GPS)}")
            SCORE += 1
            checklist["software"]["timezone"][0] = True

        return SCORE

    except Exception:
        print_exc()
        return 0


def caculate_timezone_through_GPS(exiftool_metadata: dict[str, Any]) -> float | None:
    """
    Tính timezone dạng giờ theo GPS

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số giờ
    :rtype: float
    """

    try:
        # Dùng regex lấy kinh và vĩ độ theo dạng list chứa độ, phút, giây
        pattern = r'-?\d*\.?\d+'
        if "GPSLatitude" in exiftool_metadata and "GPSLongitude" in exiftool_metadata:
            latitude_in_list = [float(num) for num in findall(pattern, exiftool_metadata["GPSLatitude"])]
            longitude_in_list = [float(num) for num in findall(pattern, exiftool_metadata["GPSLongitude"])]
        elif "GPSCoordinates" in exiftool_metadata:
            temp = [float(num) for num in findall(pattern, exiftool_metadata["GPSCoordinates"])]
            latitude_in_list, longitude_in_list = temp[:3], temp[3:]
        elif "GPSPosition" in exiftool_metadata:
            temp = [float(num) for num in findall(pattern, exiftool_metadata["GPSPosition"])]
            latitude_in_list, longitude_in_list = temp[:3], temp[3:]
        else:
            print_v("Không thể lấy được timezone qua GPS")
            return None
        
        # Tính kinh và vĩ độ    
        latitude = caculate_coordinate(latitude_in_list[0], latitude_in_list[1], latitude_in_list[2])
        longitude = caculate_coordinate(longitude_in_list[0], longitude_in_list[1], longitude_in_list[2])

        # Khởi tạo công cụ tìm kiếm
        tf = TimezoneFinder()

        # Lấy tên múi giờ (Ví dụ: 'Asia/Shanghai')
        timezone_str = tf.timezone_at(lat=latitude, lng=longitude)
        
        if timezone_str:
            # Tạo vật thể múi giờ qua tên múi giờ
            tz = timezone(timezone_str)
            # Tạo vật thể thời gian dựa trên đối tượng m
            dt = datetime.now(tz)
            # Lấy đuôi của nó (dạng +xx:xx) để tính múi giờ            
            utc_offset = dt.utcoffset().total_seconds() / 3600
            return utc_offset 
        else:
            print_v("Không lấy được múi giờ qua GPS!")
            return None
        
    except Exception:
        print_exc()
        return None
    

def caculate_coordinate(degree: int | float, minute: int | float, second: int | float) -> float:
    """
    Chuyển đổi kinh và vĩ độ từ dạng độ, phút, giây sang dạng số thực

    :param degree: Độ
    :type degree: int | float
    :param minute: Phút
    :type minute: int | float
    :param second: Giây
    :type second: int | float
    :return: Timezone theo số giờ
    :rtype: float
    """

    return degree + (minute / 60) + (second / 3600)


def extract_timezone_from_CreateDates(exiftool_metadata: dict[str, Any]) -> tuple[float] | None:
    """
    Trích xuất timezone dạng số giờ từ trường các trường CreateDate

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, Any]
    :return: Số giờ từ các trường có metadata chứa thời gian
    :rtype: tuple[float]
    """

    try:
        # %Y:%m:%d - Năm:Tháng:Ngày
        # %H:%M:%S - Giờ:Phút:Giây
        # %z - Bắt múi giờ (hỗ trợ cả dạng +07:00 hoặc +0700)
        pattern = "%Y:%m:%d %H:%M:%S%z"

        # Thực hiện lọc lấy thời gian
        dt_1 = datetime.strptime(exiftool_metadata["CreateDate"], pattern)
        dt_2 = datetime.strptime(exiftool_metadata["TrackCreateDate"], pattern)
        dt_3 = datetime.strptime(exiftool_metadata["MediaCreateDate"], pattern)

        # Tính lấy offset
        utc_offsets = (
            dt_1.utcoffset().total_seconds() / 3600,
            dt_2.utcoffset().total_seconds() / 3600,
            dt_3.utcoffset().total_seconds() / 3600
        )

        return utc_offsets
    
    except Exception:
        print_exc()
        return None
    

def check_major_brand(exiftool_metadata: dict[str, str | Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Thực hiện kiểm tra major brand

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, str | Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Có nghi ngờ thì trả về 1, ngược lại thì 0
    :rtype: int
    """

    try:
        print_v(f"Major brand là: {exiftool_metadata['MajorBrand']}")
        # Lấy metadata cần kiểm tra ra và đổi nó về viết thường
        # để dễ kiểm tra
        brand_to_check = exiftool_metadata["MajorBrand"].lower()

        # Thực hiện kiểm tra
        if brand_to_check.find("mp4 v2") != -1:
            print_v("Không có gì khả nghi ở major brand.")
            return 0
        
        if brand_to_check.find("mp4 base media v1") != -1:
            print_v("=> Nghi vấn sửa đổi hạ cấp major brand!")
            checklist["software"]["major_brand"][0] = True
            return 1
        
        if brand_to_check.find("mp4") != -1:
            print_v("=> Loại Mp4 không xác định?")
            checklist["software"]["major_brand"][0] = True
            return 1
        
        print_v("=> Không xác nhận được loại!")
        checklist["software"]["major_brand"][0] = True
        return 1

    except Exception:
        print_exc()
        return 0
    

def check_compatible_brands(exiftool_metadata: dict[str, list[str] | str | Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra trường compatile brand

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, list[str] | str |  Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        print_v(f"Compatible brands là: {exiftool_metadata['CompatibleBrands']}")
        # Nếu chỉ có 2 tag isom và mp42 thì an toàn
        if set(exiftool_metadata["CompatibleBrands"]) == {"isom", "mp42"}:
            print_v("Không có gì bất thường ở compatible brands")
            return 0
        
        # Nếu không thì kiểm tra theo trường hợp như dưới
        SCORE = 0
        if "mp41" in exiftool_metadata["CompatibleBrands"]:
            print_v("=> Nghi vấn sửa đổi hạ cấp compatible brands!")
            SCORE += 1
            checklist["software"]["compatible_brands"][0] = True

        if "iso2" in exiftool_metadata["CompatibleBrands"] or "avc1" in exiftool_metadata["CompatibleBrands"]:
            print_v("=> compatible brands được chuẩn hóa, có thể đã đi qua công cụ chỉnh sửa nào đó!")
            SCORE += 1
            checklist["software"]["compatible_brands"][0] = True

        # Trường họp qt chỉ xuất hiện khi video qua hệ máy apple
        # xác định hệ máy qua 2 tag Make hoặc Author trong metadata
        maker_info = str(exiftool_metadata.get("Make", exiftool_metadata.get("Author", ""))).lower()
        if "qt" in exiftool_metadata["CompatibleBrands"] and maker_info.find("apple") == -1:
            print_v("=> Chắc chắn đã có chỉnh sửa do có qt nhưng hệ máy không phải của apple!")
            SCORE += 1
            checklist["software"]["compatible_brands"][0] = True

        if "dash" in exiftool_metadata["CompatibleBrands"] or "iso6" in exiftool_metadata["CompatibleBrands"]:
            print_v("Có vẻ video được tải từ các trang như facebook, youtube về!")

        return SCORE
    
    except Exception:
        print_exc()
        return 0
    

def check_for_encoder(exiftool_metadata: dict[str, Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra xem có encoder không?

    :param exiftool_metadata: Metadata lấy được từ 
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Có tồn tại trả về 1, ngược lại thì 0
    :rtype: int
    """

    try:
        if "Encoder" in exiftool_metadata:
            print_v("Phát hiện có Encoder => có chỉnh sửa")
            print_v(f"Encoder đó là: {exiftool_metadata['Encoder']}")
            checklist["software"]["have_encoder"][0] = True
            return 1
        
        print_v("Không thấy encoder")
        return 0

    except Exception:
        print_exc()
        return 0
    

def check_mvhd_timescale(timescale: int, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra timescale trong hộp mvhd để tìm kiếm dấu 
    vết chỉnh sửa
    Với exiftool thì là kiểm tra trường TimeScale 
    *Hiện tại luật này mới đảm bảo đúng với môi trường 
    trong bài thực nghiệm

    
    :param timescale: Timescale của box mvhd
    :type timescale: int
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Có tồn tại trả về 1, ngược lại thì 0
    :rtype: int
    """
    
    try:
        # Danh sách các timescale nguyên bản phổ biến nhất trên thiết bị di động, có thể sẽ dùng
        # 600: Chuẩn Apple (iPhone)
        # 10000: Chuẩn của Samsung
        # 90000: Chuẩn điện thoại/camera dùng MPEG
        # 1000000: Chuẩn micro-giây
        # STANDARD_TIMESCALES = {600, 10000, 90000, 1000000}

        if timescale == 1000:
            print_v("Timescale = 1000, rất có thể video đã bị render/mux bởi các công cụ chỉnh sửa!")
            checklist["software"]["mvhd_timescale"][0] = True
            return 1

        print_v(f"Timescale ở mvhd là {timescale}, có vẻ an toàn")
        return 0

    except Exception:
        print_exc()
        return 0
    

def check_media_language(exiftool_metadata: dict[str, Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra sự tồn tại của trường MediaLanguageCode
    trong metadata lấy từ exiftool

    :param exiftool_metadata: Metadata lấy bằng exiftool
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Có tồn tại trả về 1, ngược lại thì 0
    :rtype: int
    """

    try:
        if "MediaLanguageCode" in exiftool_metadata:
            print_v("Phát hiện sự tồn tại của trường MediaLanguageCode!")
            checklist["software"]["media_language"][0] = True
            return 1

        return 0
    
    except Exception:
        print_exc()
        return 0


def check_fps(exiftool_metadata: dict[str, Any], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra tính đáng nghi của trường fps (VideoFrameRate)

    :param exiftool_metadata: Metadata lấy bằng exiftool
    :type exiftool_metadata: dict[str, Any]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Có tồn tại trả về 1, ngược lại thì 0
    :rtype: int
    """

    try:
        print_v(f"FPS của video này là: {exiftool_metadata["VideoFrameRate"]}")
        if exiftool_metadata["VideoFrameRate"] % 1 == 0:
            print_v("=> Có nghi vấn sửa đổi")
            checklist["software"]["suspicious_fps"][0] = True
            return 1
        
        print_v("=> Có vẻ an toàn")
        return 0

    except Exception:
        print_exc()
        return 0