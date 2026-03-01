from misc import print_v
from traceback import print_exc
from subprocess import run
from os import environ, path
from json import loads
from typing import Any
from collections import defaultdict
from datetime import datetime
from re import search


def check_exiftool_time(file_path: str, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]], time_related: dict[str, Any]) -> int:
    """
    Thực hiện kiểm tra chéo các trường thời gian lấy được từ exiftool.
    Một số công cụ có thể chỉ sửa đổi một số trường thời gian nhất định,
    để lại dấu vết khi so sánh chúng với nhau. 


    :param file_path: Đường dẫn đến file
    :type file_path: str
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str]  |  dict[str, list[bool, str]]]
    :param time_related: Trường thời gian tổng thể, để cho phân tích sau này
    :type time_related: dict[str, Any]
    :return: Số lần vi phạm
    :rtype: int
    """

    if checklist["time_consistency"]["no_time"][0]:
        print_v("Từ chối trích xuất do không thể tìm thấy thông tin về thời gian tại các hộp")
        return 0

    try:
        SCORE = 0
        # Ngưỡng cho phép chênh lệch giữa các mốc thời gian (giây)
        THRESHOLD_SECONDS = 5 

        # Thực hiện trích xuất
        metadata = extract_time_by_exiftool(file_path)
        if not metadata:
            print_v("Không thể trích xuất metadata thời gian bằng exiftool.")
            return 0

        time_related["EXIFTOOL_METADATA"] = metadata

        # Thực hiện chuyển đổi sang dạng mà có thể kiểm tra dễ dàng hơn
        time_data = parse_output(metadata)

        # Kiểm tra c_time và m_time trên cùng 1 hộp, tương tự như trong time_consistency_rules
        print_v("Kiểm tra các cặp c_time và m_time (Exiftool)")
        
        # QuickTime
        print_v("Thực hiện kiểm tra tại Quick Time")
        if time_data.get('mvhd_c') and time_data.get('mvhd_m'):
            # Giả định rằng các cặp thời gian được trích xuất theo thứ tự
            for c_time, m_time in zip(time_data['mvhd_c'], time_data['mvhd_m']):
                # Cách kiểm tra i hệt cách mà kiểu tra c_time và m_time trên các hộp
                if compare_c_n_m(c_time, m_time):
                    SCORE += 1
                    checklist["time_consistency"]["c_n_m_time_in_same_box"][0] = True

        # Track
        print_v("Thực hiện kiểm tra các Track")
        if time_data.get('tkhd_c') and time_data.get('tkhd_m'):
            for i, (c_time, m_time) in enumerate(zip(time_data['tkhd_c'], time_data['tkhd_m'])):
                print_v(f"(Track) #{i+1}")
                if compare_c_n_m(c_time, m_time):
                    SCORE += 1
                    checklist["time_consistency"]["c_n_m_time_in_same_box"][0] = True

        # Media
        print_v("Thực hiện kiểm tra các media")
        if time_data.get('mdhd_c') and time_data.get('mdhd_m'):
            for i, (c_time, m_time) in enumerate(zip(time_data['mdhd_c'], time_data['mdhd_m'])):
                print_v(f"(Media) #{i+1}")
                if compare_c_n_m(c_time, m_time):
                    SCORE += 1
                    checklist["time_consistency"]["c_n_m_time_in_same_box"][0] = True

        # Thực hiện tách riêng và kiểm tra c_date
        all_creation_dates = time_data['mvhd_c'] + time_data['tkhd_c'] + time_data['mdhd_c']

        # Nếu không lấy được cái gì thì bỏ qua
        if not all_creation_dates:
            print_v("Không tìm thấy các trường CreateDate trong metadata của exiftool.")
            return 0

        # Thưc hiện kiểm tra toàn bộ CreateDate
        if all_creation_dates:
            # Lấy thời gian giống nhau nhiều nhất
            most_common_date = max(set(all_creation_dates), key=all_creation_dates.count)
            print_v(f"Mốc thời gian tạo (CreateDate) phổ biến nhất: {most_common_date}")

            # Thực hiện kiểm tra từng trường 1
            for group, dates in {'mvhd': time_data['mvhd_c'], 'tkhd': time_data['tkhd_c'], 'mdhd': time_data['mdhd_c']}.items():
                for date in dates:
                    if abs((date - most_common_date).total_seconds()) > THRESHOLD_SECONDS:
                        print_v(f"-> Phát hiện mốc thời gian tạo bất thường ở {group}: {date}")
                        SCORE += 1
                        checklist["time_consistency"]["exiftool_time_discrepancy"][0] = True

        return SCORE
    
    except Exception:
        print_exc()
        return 0


def extract_time_by_exiftool(file_path: str) -> dict[str, Any] | None:
    """
    Lấy metadata liên quan đến thời gian sử dụng exiftool vì công cụ
    có động đến các metadata trong hộp XMP nên sẽ cần thiết trong công
    cuộc kiểm tra

    :param file_path: Đường dẫn đến file
    :type file_path: str
    :return: metadata được trả về
    :rtype: dict[str, Any]
    """

    exiftool = environ.get("EXIFTOOL_PATH", r"exiftool\exiftool.exe")
    if not path.exists(exiftool):
        print("Không tìm thấy đường dẫn của exiftool")
        return None
    
    try:
        # Trường hợp đặc biệt, có vể công cụ exiftool đã thực hiện ghi đè lên
        # file 1 hộp XMP nên trường thời gian lấy được là từ hộp này, trong khi
        # phần thời gian chính gốc lại không bị chỉnh sửa, nên giờ phải từ lấy nó
        # ra để kiểm tra.
        command = [exiftool, "-a", "-G1", "-s", "-time:all", "-json", file_path]
        result = run(
            command,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        if result.returncode == 0:
            metadata = loads(result.stdout)[0]
            return metadata
        else:
            print("Lỗi trong khi chạy tool")
            return None
        
    except Exception:
        print_exc()
        return None


def parse_output(metadata: dict[str, Any]) -> defaultdict[list[datetime]]:
    """
    Lọc ra các trường thời gian cần thiết.

    :param metadata: metadata lấy được từ câu lệnh
    :type metadata: dict[str, Any]
    :return: Trường thời gian đã được phân loại
    :rtype: defaultdict[list[datetime]]
    """

    # Phân loại các trường thời gian từ metadata
    time_data = defaultdict(list)
    # Regex để lấy phần YYYY:MM:DD HH:MM:SS, bỏ qua timezone
    pattern = r'(\d{4}:\d{2}:\d{2} \d{2}:\d{2}:\d{2})'

    for key, value in metadata.items():
        if 'Date' in key and isinstance(value, str):
            match = search(pattern, value)
            if match:
                dt_str = match.group(1)
                dt_obj = datetime.strptime(dt_str, '%Y:%m:%d %H:%M:%S')
                    
                # Phân loại theo mvhd (QuickTime), tkhd (Track), mdhd (Media)
                if key.startswith('QuickTime'):
                    if 'CreateDate' in key:
                        time_data['mvhd_c'].append(dt_obj)
                    elif 'ModifyDate' in key:
                        time_data['mvhd_m'].append(dt_obj)
                elif key.startswith('Track'):
                    if 'TrackCreateDate' in key:
                        time_data['tkhd_c'].append(dt_obj)
                    elif 'TrackModifyDate' in key:
                        time_data['tkhd_m'].append(dt_obj)
                    elif 'MediaCreateDate' in key:
                        time_data['mdhd_c'].append(dt_obj)
                    elif 'MediaModifyDate' in key:
                        time_data['mdhd_m'].append(dt_obj)
        
    return time_data


def compare_c_n_m(c_time: datetime, m_time: datetime) -> bool:
    """
    1 bản khác của kiểm tra c_n_m

    :param c_time: Creation time
    :type c_time: datetime
    :param m_time: Modification time
    :type m_time: datetime
    :return: Có chệnh lệch hay không
    :rtype: bool
    """
    
    try:
        if (c_time - m_time).total_seconds() > 60:
            print_v("Có dấu hiệu chỉnh sửa")
            if c_time > m_time:
                print_v("Có vẻ c_time > m_time!")
            else:
                print_v("c_time < m_time? Vô lý!!!")
            print_v(f"Chênh lệch: {abs((c_time - m_time).total_seconds())}")
            return True
        else:
            print_v("c_time sấp xỉ m_time, an toàn")
            return False

    except Exception:
        print_exc()
        return False


def print_exiftool_time_metadata(metadata: dict[str, Any]) -> None:
    """
    In kết quả thời gian parse được từ exiftool.

    :param metadata: metadata lấy được từ exiftool
    :type metadata: dict[str, Any]
    """
    try:
        print("\nThời gian lấy được từ Exiftool (UTC+0):")
        
        # Group by source (QuickTime, Track1, Track2, etc.)
        grouped_times = defaultdict(dict)
        for key, value in metadata.items():
            if 'Date' in key and ':' in key:
                source, time_field = key.split(':', 1)
                grouped_times[source][time_field] = value

        # Print QuickTime (mvhd equivalent)
        if 'QuickTime' in grouped_times:
            print("Từ QuickTime header:")
            if 'CreateDate' in grouped_times['QuickTime']:
                print(f"    CreateDate: {grouped_times['QuickTime']['CreateDate']}")
            if 'ModifyDate' in grouped_times['QuickTime']:
                print(f"    ModifyDate: {grouped_times['QuickTime']['ModifyDate']}")

        # Print Tracks
        track_keys = sorted([key for key in grouped_times if key.startswith('Track')])
        for track_key in track_keys:
            print(f"Từ {track_key}:")
            if 'TrackCreateDate' in grouped_times[track_key]:
                print(f"    TrackCreateDate: {grouped_times[track_key]['TrackCreateDate']}")
            if 'TrackModifyDate' in grouped_times[track_key]:
                print(f"    TrackModifyDate: {grouped_times[track_key]['TrackModifyDate']}")
            if 'MediaCreateDate' in grouped_times[track_key]:
                print(f"    MediaCreateDate: {grouped_times[track_key]['MediaCreateDate']}")
            if 'MediaModifyDate' in grouped_times[track_key]:
                print(f"    MediaModifyDate: {grouped_times[track_key]['MediaModifyDate']}")
                
    except Exception:
        print_exc()
