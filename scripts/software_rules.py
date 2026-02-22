from typing import Any
from traceback import print_exc
from re import findall
from timezonefinder import TimezoneFinder
from datetime import datetime
from pytz import timezone


def check_software_tool(exiftool_metadata: dict[str, Any]) -> int:
    """
    Tổng hợp các luật kiểm tra liên quan đến phần mềm

    :param exiftool_metadata: Metadata lấy bằng exiftool
    :type exiftool_metadata: dict[str, Any]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    pass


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
            print("Video được tải từ trên mạng về hoặc bị chỉnh sửa loại bỏ metadata về GPS")
            return False
        elif any(check_absent_GPS_metadata):
            print("1 số metadata liên quan đến GPS không xuất hiện")
            return True
        else:
            return True

    except Exception:
        print_exc()
        return False
    

def check_timezone_difference(exiftool_metadata: dict[str, Any]) -> int:
    """
    Kiểm tra sự khác nhau về timezone tính từ GPS và lấy từ CreateDate

    :param exiftool_metadata: Metadata lấy từ exiftool
    :type exiftool_metadata: dict[str, Any]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try: 
        # Thực hiện lấy timezone từ các trường liên quan
        timezone_from_GPS = caculate_timezone_through_GPS(exiftool_metadata)
        timezone_from_CreateDate = extract_timezone_from_CreateDate(exiftool_metadata)

        # Thực hiện so sánh
        if timezone_from_GPS == timezone_from_CreateDate:
            print("Không có sự khác biệt!")
            return 0
        else:
            print("Có sự khác biệt giữa timezone từ GPS và CreateDate")
            print(f"Chênh lệch: {abs(timezone_from_CreateDate - timezone_from_GPS)}")
            return 1


    except Exception:
        print_exc()
        return 1


def caculate_timezone_through_GPS(exiftool_metadata: dict[str, Any]) -> float:
    """
    Tính timezone dạng giờ theo GPS

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, Any]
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
            print("Không lấy được múi giờ qua GPS!")
            return -1
        
    except Exception:
        print_exc()
        return -1
    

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


def extract_timezone_from_CreateDate(exiftool_metadata: dict[str, Any]) -> float:
    """
    Trích xuất timezone dạng số giờ từ trường CreateDate

    :param exiftool_metadata: Metadata lấy được từ exiftool
    :type exiftool_metadata: dict[str, Any]
    :return: Số giờ
    :rtype: float
    """

    try:
        # %Y:%m:%d - Năm:Tháng:Ngày
        # %H:%M:%S - Giờ:Phút:Giây
        # %z - Bắt múi giờ (hỗ trợ cả dạng +07:00 hoặc +0700)
        dt = datetime.strptime(exiftool_metadata["CreateDate"], "%Y:%m:%d %H:%M:%S%z")

        # Tính lấy offset
        utc_offset = dt.utcoffset().total_seconds() / 3600
        return utc_offset
    
    except Exception:
        print_exc()
        return -1