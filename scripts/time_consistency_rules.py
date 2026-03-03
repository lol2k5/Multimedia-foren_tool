from misc import print_v
from collections import defaultdict
from datetime import datetime
from traceback import print_exc
from typing import Any


def check_time_consistency(metadata: defaultdict[str, defaultdict | list | str | int], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]], time_related: dict[str, Any]) -> int:
    """
    Hàm tổng hợp số điểm từ luật liên quan tới thời gian

    :param metadata: Metadata của file
    :type metadata: defaultdict[str, defaultdict  |  list  |  str  |  int]
    :param checklist: Checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :param time_related: Trường thời gian tổng thể, để cho phân tích sau này
    :type time_related: dict[str, Any]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:

        # Logic chung sẽ nằm ở 3 loại box mvhd, tkhd và mdhd
        # Tùy loại máy mà có thể có thêm nhưng vô hình chung 
        # là sẽ tập trung vào 3 cái này
        # mvhd (Movie Header): Chứa thông tin chung cho toàn 
        # bộ video (Creation Time, Modification Time, Duration).
        # tkhd (Track Header): Chứa thông tin riêng cho từng 
        # luồng (Video track, Audio track). Mỗi track có thời gian tạo/sửa riêng.
        # mdhd (Media Header): Chứa thông tin chi tiết về media trong track đó.
        # *1 số công cụ sửa đổi có thay đổi tkhd nhưng không với mdhd
        
        # Thực hiện lấy creation time và modification time của các hộp
        # Sẽ được viết tắt là c_time và m_time
        if not checklist["integrity"]["is_fragment"][0]:
            mvhd_c_n_m_time, tkhd_c_n_m_time, mdhd_c_n_m_time = extract_c_n_m_time(metadata)
            time_related["MVHD_C_N_M_TIME"] = mvhd_c_n_m_time
            time_related["TKHD_C_N_M_TIME"] = tkhd_c_n_m_time
            time_related["MDHD_C_N_M_TIME"] = mdhd_c_n_m_time
        
        # Thực hiện lấy duration từ hộp mvhd
        mvhd_duration = metadata["moov"]["mvhd"]["duration"]
        # Thực hiện lấy timescale
        mvhd_timescale = metadata["moov"]["mvhd"]["timescale"]

        # Lấy duration samples, nói cách khác là độ dài tổng thể của video thô
        # Nếu cắt ghép làm video ngắn lại không cẩn thận thì phần dữ liệu này
        # vẫn còn
        duration_samples = extract_total_duration_sample(metadata)
            
        FINAL_SCORE = 0
        if mvhd_c_n_m_time != None and tkhd_c_n_m_time != None and mdhd_c_n_m_time != None:
            FINAL_SCORE += check_c_n_m_in_each_box(mvhd_c_n_m_time, tkhd_c_n_m_time, mdhd_c_n_m_time, checklist)
            FINAL_SCORE += cross_check_c_n_m(mvhd_c_n_m_time, tkhd_c_n_m_time, mdhd_c_n_m_time, checklist)
        else:
            print_v("Không trích xuấ được thời gian ra khỏi các hộp")
            FINAL_SCORE += 1
            checklist["time_consistency"]["no_time"][0] = True

        if duration_samples != None:
            FINAL_SCORE += compare_mvhd_and_duration_samples(mvhd_duration, duration_samples, mvhd_timescale, checklist)

        return FINAL_SCORE
    
    except Exception:
        print_exc()
        return 0


def extract_c_n_m_time(metadata: defaultdict[str, defaultdict | list | str | int]) -> tuple[tuple[datetime], defaultdict[str, datetime | list[datetime]], defaultdict[str, datetime | list[datetime]]] | None:
    """
    Thực hiện lấy c_time và m_time từ các hộp tương ứng

    :param metadata: Metadata của hộp
    :type metadata: defaultdict[str, defaultdict  |  list  |  str  |  int]
    :return: c_time và m_time nằm tại các hộp tương ứng
    :rtype: tuple[tuple[datetime], defaultdict[str, datetime | list[datetime]], defaultdict[str, datetime | list[datetime]]] | None
    """

    try:
        mvhd_box = metadata["moov"]["mvhd"]
        trak_boxs = metadata["moov"]["trak"]

        if mvhd_box["creation_time"] == None or mvhd_box["modification_time"] == None:
            print_v("Không trích xuất được thời gian")
            return None, None, None

        # Trong 1 container chỉ có 1 box mvhd
        mvhd_c_n_m_time: tuple[datetime] = (mvhd_box["creation_time"], mvhd_box["modification_time"])

        # Tuy nhiên thì thường có từ 2 box tkhd và mdhd trở lên
        tkhd_c_n_m_time = defaultdict(defaultdict)
        mdhd_c_n_m_time = defaultdict(defaultdict)
        for i in range(len(trak_boxs)):
            # Lấy loại trak
            trak_type = trak_boxs[i]["mdia"]["hdlr"]["handler_type"]

            # Gán giá trị cho box tkhd tương ứng 
            tkhd_box = trak_boxs[i]["tkhd"]
            assign_c_n_m_to_var(trak_type, tkhd_c_n_m_time, tkhd_box["creation_time"], tkhd_box["modification_time"])
            
            # Tương tự với mdhd
            mdhd_box = trak_boxs[i]["mdia"]["mdhd"]
            assign_c_n_m_to_var(trak_type, mdhd_c_n_m_time, mdhd_box["creation_time"], mdhd_box["modification_time"])

        return mvhd_c_n_m_time, tkhd_c_n_m_time, mdhd_c_n_m_time

    except:
        print_exc()
        return None, None, None


def assign_c_n_m_to_var(trak_type: str, current_var: defaultdict[str, list | Any], c_time : datetime, m_time:datetime) -> None:
    """
    Hàm hỗ trợ gán c_time và m_time cho các box tkhd và mdhd

    :param trak_type: Loại hộp trak
    :type trak_type: str
    :param current_var: Biến cần gán cho hiện tại
    :type current_var: defaultdict[str, list  |  Any]
    :param c_time: c_time tương ứng
    :type c_time: datetime
    :param m_time: m_time tương ứng
    :type m_time: datetime
    """

    try:
        # Nếu đã từng gán giá trị từ 1 box có cùng loại rồi
        # thì thực hiện đưa nó thành 1 list
        if trak_type in current_var:
            if not isinstance(current_var[trak_type], list):
                current_var[trak_type] = [current_var[trak_type]]
            current_var[trak_type].append((c_time, m_time))

        # Không thì gán như bình thường
        else:
            current_var[trak_type] = (c_time, m_time)

    except Exception:
        print_exc()


def check_c_n_m_in_each_box(mvhd_c_n_m_time: tuple[datetime], tkhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]], mdhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Thực hiện so sánh c_time và m_time trên từng hộp

    :param mvhd_c_n_m_time: c_time và m_time trên hộp mvhd
    :type mvhd_c_n_m_time: tuple[datetime]
    :param tkhd_c_n_m_time: c_time và m_time trên các hộp tkhd
    :type tkhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    :param mdhd_c_n_m_time: c_time và m_time trên các hộp mdhd
    :type mdhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        # Hơi rối tí thông cảm, việc chia thành nhiều hàm có thể gây phân mảnh
        TOTAL_SCORE = 0

        print_v("Kiểm tra hộp mvdh!")
        TOTAL_SCORE += compare_c_n_m_in_the_same_box(mvhd_c_n_m_time, checklist)

        print_v("Kiểm tra các hộp vide ở tkhd và mvhd!")
        trak_type = "vide"
        if isinstance(tkhd_c_n_m_time[trak_type], list):
            for vide_tkhd_time in tkhd_c_n_m_time[trak_type]:
                TOTAL_SCORE += compare_c_n_m_in_the_same_box(vide_tkhd_time, checklist)
        elif tkhd_c_n_m_time[trak_type] != None:
            TOTAL_SCORE += compare_c_n_m_in_the_same_box(tkhd_c_n_m_time[trak_type], checklist)

        if isinstance(mdhd_c_n_m_time[trak_type], list):
            for vide_mdhd_time in mdhd_c_n_m_time[trak_type]:
                TOTAL_SCORE += compare_c_n_m_in_the_same_box(vide_mdhd_time, checklist)
        elif mdhd_c_n_m_time[trak_type] != None:
            TOTAL_SCORE += compare_c_n_m_in_the_same_box(mdhd_c_n_m_time[trak_type], checklist)

        print_v("Kiểm tra các hộp soun ở tkhd và mvhd!")
        trak_type = "soun"
        if isinstance(tkhd_c_n_m_time[trak_type], list):
            for vide_tkhd_time in tkhd_c_n_m_time[trak_type]:
                TOTAL_SCORE += compare_c_n_m_in_the_same_box(vide_tkhd_time, checklist)
        elif tkhd_c_n_m_time[trak_type] != None:
            TOTAL_SCORE += compare_c_n_m_in_the_same_box(tkhd_c_n_m_time[trak_type], checklist)

        if isinstance(mdhd_c_n_m_time[trak_type], list):
            for vide_mdhd_time in mdhd_c_n_m_time[trak_type]:
                TOTAL_SCORE += compare_c_n_m_in_the_same_box(vide_mdhd_time, checklist)
        elif mdhd_c_n_m_time[trak_type] != None:
            TOTAL_SCORE += compare_c_n_m_in_the_same_box(mdhd_c_n_m_time[trak_type], checklist)

        return TOTAL_SCORE

    except Exception:
        print_exc()
        return 0


def compare_c_n_m_in_the_same_box(c_n_m: tuple[datetime], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra c_time và m_time trên cùng 1 hộp

    :param c_n_m: c_time và m_time của hộp đó
    :type c_n_m: tuple[datetime]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """
    
    try:
        # Chắc là đủ rõ ràng rồi
        # c_n_m[0] là c_time
        # c_n_m[1] là m_time
        SCORE = 0

        if abs((c_n_m[0] - c_n_m[1]).total_seconds()) > 60:
            print_v("Có dấu hiệu chỉnh sửa")
            if c_n_m[0] > c_n_m[1]:
                print_v("Có vẻ c_time > m_time!")
                SCORE += 1
            else:
                print_v("c_time < m_time? Vô lý!!!")
                SCORE += 1
            print_v(f"Chênh lệch: {abs((c_n_m[0] - c_n_m[1]).total_seconds())}")
            checklist["time_consistency"]["c_n_m_time_in_same_box"][0] = True
        else:
            print_v("c_time sấp xỉ m_time, an toàn")

        return SCORE

    except Exception:
        print_exc()
        return 0
    

def cross_check_c_n_m(mvhd_c_n_m_time: tuple[datetime], tkhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]], mdhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Hàm thực hiện kiểm tra chéo các hộp với nhau
    * Sau nghiên cứu phát hiện các công cụ thay đổi được mvhd
    => mvhd không còn quá đáng tin

    :param mvhd_c_n_m_time: c_time và m_time trên hộp mvhd
    :type mvhd_c_n_m_time: tuple[datetime]
    :param tkhd_c_n_m_time: c_time và m_time trên các hộp tkhd
    :type tkhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    :param mdhd_c_n_m_time: c_time và m_time trên các hộp mdhd
    :type mdhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        # Điểm tổng
        SCORE = 0
        # Ngưỡng cho phép
        THRESHOLD = 5
        has_many_vide = isinstance(tkhd_c_n_m_time["vide"], list)
        has_many_soun = isinstance(tkhd_c_n_m_time["soun"], list)

        # Tình uống A: So sánh c_time giữa mvhd và tkhd
        # Thời gian tạo của mvhd (toàn bộ phim) và tkhd 
        # (các track video/audio) thường trùng khớp nhau 
        # (hoặc lệch cực ít).
        # Nếu có lệnh thì đó là dấu hiệu của Remuxing, 
        # Repackaging (Đóng gói lại). Có thể hiểu là file
        # này là một "vỏ container" mới được tạo ra để chứa 
        # các track video cũ.
        # => Cực kì nghiêm trọng
        
        print_v("Kiểm tra chéo mvhd và tkhd")
        trak_type = "vide"
        if has_many_vide:
            for vide_tkhd_time in tkhd_c_n_m_time[trak_type]:
                if abs((mvhd_c_n_m_time[0] - vide_tkhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("1 trong các vide tkhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd, có dấu hiệu bị đóng gói lại")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_tkhd"][0] = True
                else:
                    print_v("An toàn")
        elif tkhd_c_n_m_time[trak_type] != None:
            if abs((mvhd_c_n_m_time[0] - tkhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Vide tkhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd, có dấu hiệu bị đóng gói lại")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_tkhd"][0] = True
            else:
                print_v("An toàn")

        trak_type = "soun"
        if has_many_soun:
            for soun_tkhd_time in tkhd_c_n_m_time[trak_type]:
                if abs((mvhd_c_n_m_time[0] - soun_tkhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("1 trong các soun tkhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd, có dấu hiệu bị đóng gói lại")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_tkhd"][0] = True
                else:
                    print_v("An toàn")
        elif tkhd_c_n_m_time[trak_type] != None:
            if abs((mvhd_c_n_m_time[0] - tkhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Soun tkhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd, có dấu hiệu bị đóng gói lại")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_tkhd"][0] = True
            else:
                print_v("An toàn")


        # Tình uống B: So sánh c_time giữa tkhd và mdhd
        # Chúng phải đồng bộ, nếu bị phát hiện thì là 
        # có sự can thiệp vào cấu trúc file. Phần mềm 
        # chỉnh sửa đã cập nhật thông tin hiển thị của 
        # track (tkhd) để khớp với timeline mới, nhưng 
        # dữ liệu gốc (mdhd) vẫn giữ nguyên thời gian cũ.
        # => Do sử dụng các công cụ chỉnh sửa nhanh, nó không
        # đi chỉnh sửa quá sâu nên mới như thế.
        
        print_v("Kiểm tra chéo tkhd và mdhd")
        trak_type = "vide"
        if has_many_vide:
            for vide_tkhd_time, vide_mdhd_time in zip(tkhd_c_n_m_time[trak_type], mdhd_c_n_m_time[trak_type]):
                if abs((vide_tkhd_time[0] - vide_mdhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("Có dấu hiệu của công cụ chỉnh sửa nhanh")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["tkhd_and_mdhd"][0] = True
                else:
                    print_v("An toàn")
        elif tkhd_c_n_m_time[trak_type] != None and mdhd_c_n_m_time[trak_type] != None:
            if abs((tkhd_c_n_m_time[trak_type][0] - mdhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Có dấu hiệu của công cụ chỉnh sửa nhanh")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["tkhd_and_mdhd"][0] = True
            else:
                print_v("An toàn")

        trak_type = "soun"
        if has_many_soun:
            for soun_tkhd_time, soun_mdhd_time in zip(tkhd_c_n_m_time[trak_type], mdhd_c_n_m_time[trak_type]):
                if abs((soun_tkhd_time[0] - soun_mdhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("Có dấu hiệu của công cụ chỉnh sửa nhanh")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["tkhd_and_mdhd"][0] = True
                else:
                    print_v("An toàn")
        elif tkhd_c_n_m_time[trak_type] != None and mdhd_c_n_m_time[trak_type] != None:
            if abs((tkhd_c_n_m_time[trak_type][0] - mdhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Có dấu hiệu của công cụ chỉnh sửa nhanh")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["tkhd_and_mdhd"][0] = True
            else:
                print_v("An toàn")


        # Tình uống C: So sánh c_time giữa mvhd và mdhd
        # => File MP4 này chỉ là một bản sao hoặc bản dựng
        # lại. Nó không chứng minh được sự kiện trong video
        # đang diễn ra tại thời điểm tạo file. Nếu ai đó
        # khẳng định "Video này vừa quay xong và gửi ngay",
        # thì đây là bằng chứng bác bỏ điều đó.

        print_v("Kiểm tra chéo mvhd và mdhd")
        trak_type = "vide"
        if has_many_vide:
            for vide_mdhd_time in mdhd_c_n_m_time[trak_type]:
                if abs((mvhd_c_n_m_time[0] - vide_mdhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("1 trong các vide mdhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_mdhd"][0] = True
                else:
                    print_v("An toàn")
        elif mdhd_c_n_m_time[trak_type] != None:
            if abs((mvhd_c_n_m_time[0] - mdhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Vide mdhd có nghi vấn bị sửa đổi, hoặc là có thay đổi ở mvhd")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_mdhd"][0] = True
            else:
                print_v("An toàn")

        trak_type = "soun"
        if has_many_soun:
            for soun_mdhd_time in mdhd_c_n_m_time[trak_type]:
                if abs((mvhd_c_n_m_time[0] - soun_mdhd_time[0]).total_seconds()) > THRESHOLD:
                    print_v("1 trong các soun mdhd có nghi vấn bị sửa đổi")
                    SCORE += 1
                    checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_mdhd"][0] = True
                else:
                    print_v("An toàn")
        elif mdhd_c_n_m_time[trak_type] != None:
            if abs((mvhd_c_n_m_time[0] - mdhd_c_n_m_time[trak_type][0]).total_seconds()) > THRESHOLD:
                print_v("Soun mdhd có nghi vấn bị sửa đổi")
                SCORE += 1
                checklist["time_consistency"]["cross_check_c_n_m"]["mvhd_and_mdhd"][0] = True
            else:
                print_v("An toàn")

        return SCORE

    except Exception:
        print_exc()
        return 0
    

def extract_total_duration_sample(metadata: defaultdict[str, defaultdict | list | str | int]) -> defaultdict[str, int | list[int]] | None:
    """
    Lấy tổng thời lượng thực tế của toàn bộ các khung hình (frames) của mỗi box trak đó
    Lấy theo giây thật (đã chia cho timescale)
    
    :param metadata: Metadata của file đó
    :type metadata: defaultdict[str, defaultdict  |  list  |  str  |  int]
    :return: Các tổng thời lượng được phân loại trước đó
    :rtype: defaultdict[str, int | list[int]] | None
    """

    try:
        total_duration: defaultdict[str, int | list[int]] = defaultdict(defaultdict)
        
        # Thực hiện khai thác mỗi box trak
        if isinstance(metadata["moov"]["trak"], list):
            for trak_box in metadata["moov"]["trak"]:
                trak_type = trak_box["mdia"]["hdlr"]["handler_type"]
                timescale = trak_box["mdia"]["mdhd"]["timescale"]
                temp = 0

                # Lây entrie ra và thực hiện tính tổng
                for entrie in trak_box["mdia"]["minf"]["stbl"]["stts"]["entries"]:
                    temp += entrie["sample_duration"] * entrie["sample_count"]

                # Tính xong thì thực hiện thêm chúng vào biến trả về
                if trak_type in total_duration:
                    if not isinstance(total_duration[trak_type], list):
                        total_duration[trak_type] = [total_duration[trak_type]]
                    total_duration[trak_type].append(temp / timescale)
                else:
                    total_duration[trak_type] = temp / timescale
        else:
            trak_box = metadata["moov"]["trak"]
            trak_type = trak_box["mdia"]["hdlr"]["handler_type"]
            timescale = trak_box["mdia"]["mdhd"]["timescale"]
            temp = 0

            # Lây entrie ra và thực hiện tính tổng
            for entrie in trak_box["mdia"]["minf"]["stbl"]["stts"]["entries"]:
                temp += entrie["sample_duration"] * entrie["sample_count"]
            
            # Tính xong thì thực hiện thêm chúng vào biến trả về
            if trak_type in total_duration:
                if not isinstance(total_duration[trak_type], list):
                    total_duration[trak_type] = [total_duration[trak_type]]
                total_duration[trak_type].append(temp / timescale)
            else:
                total_duration[trak_type] = temp / timescale

        return total_duration

    except Exception:
        print_exc()
        return None
    

def compare_mvhd_and_duration_samples(mvhd_duration: int, duration_samples: defaultdict[str, int | list[int]], timescale: int, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    So sánh duration của mvhd và tổng duration của từng entrie trong box stts 
    của từng box trak

    :param mvhd_duration: Duration của mvhd
    :type mvhd_duration: int
    :param duration_samples: Duration của từng box
    :type duration_samples: defaultdict[str, int  |  list[int]]
    :param timescale: Timescale của video
    :type timescale: int
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]
    :return: Tổng điểm
    :rtype: int
    """

    try:
        # Khai báo số điểm cần tính
        SCORE = 0
        # Tính thời gian ra đơn vị giây
        mvhd_duration_per_s = mvhd_duration / timescale

        print_v("So sánh mvhd và duration samples")
        # Thực hiện so sánh từng phần thời gian lấy được
        for trak_type in duration_samples:
            # Nếu có nhiều hơn 1 box cùng loại thì thực hiện
            # so sánh từng cái 1
            if isinstance(duration_samples[trak_type], list):
                for smaller_box_duration in duration_samples[trak_type]:
                    # Tính lượng thời gian cách biệt
                    diff = abs(mvhd_duration_per_s - smaller_box_duration)
                    
                    # Nếu cách biệt quá 1.5 giây thì chắc chắn có vấn đề
                    if diff > 1.5:
                        print_v(f"1 box loại {trak_type} có vấn đề, có dấu hiệu cắt xén ẩu (Truncated/Trimmed)")
                        SCORE += 1
                        checklist["time_consistency"]["duration_samples"][0] = True
                    
                    # Nếu cách biệt trong khoảng 0.5 đến gần 1.5, có thể do điện thoại lag nên bị vậy
                    elif diff > 0.5:
                        print_v(f"1 box loại {trak_type} có thể có vấn đề, có thể bị cắt xén ẩu") 
                        SCORE += 1
                        checklist["time_consistency"]["duration_samples"][0] = True
                    
                    # Trường hợp còn lại thì là không có vấn đề gì
                    else:
                        print_v(f"1 box loại {trak_type} an toàn!")
                    print_v(f"Lệch khoảng {diff} giây")
            
            # Không thì thực hiện như bình thường
            else:
                diff = abs(mvhd_duration_per_s - duration_samples[trak_type])
                if diff > 1.5:
                    print_v(f"Box loại {trak_type} có vấn đề, có dấu hiệu cắt xén ẩu (Truncated/Trimmed)")
                    SCORE += 1
                    checklist["time_consistency"]["duration_samples"][0] = True
                elif diff > 0.5:
                    print_v(f"Box loại {trak_type} có thể có vấn đề, có thể bị cắt xén ẩu") 
                    SCORE += 1
                    checklist["time_consistency"]["duration_samples"][0] = True
                else:
                    print_v(f"Box loại {trak_type} an toàn!")
                print_v(f"Lệch khoảng {diff} giây")

        return SCORE

    except Exception:
        print_exc()
        return 0
    

def print_time_metadata(mvhd_c_n_m_time: tuple[datetime], tkhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]], mdhd_c_n_m_time: defaultdict[str, tuple[datetime] | list[tuple[datetime]]]) -> None:
    """
    In kết quả parse được qua tìm kiếm trên các box

    :param mvhd_c_n_m_time: c_time và m_time trên hộp mvhd
    :type mvhd_c_n_m_time: tuple[datetime]
    :param tkhd_c_n_m_time: c_time và m_time trên các hộp tkhd
    :type tkhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    :param mdhd_c_n_m_time: c_time và m_time trên các hộp mdhd
    :type mdhd_c_n_m_time: defaultdict[str, tuple[datetime]  |  list[tuple[datetime]]]
    """

    try:
        print("Thời gian lấy được từ hộp mvhd:")
        print("    Creation Time:", str(mvhd_c_n_m_time[0]))
        print("    Modification Time:", str(mvhd_c_n_m_time[1]))

        print("Thời gian lấy được từ hộp tkhd:")
        for type_of_box in tkhd_c_n_m_time:
            cur_type = tkhd_c_n_m_time[type_of_box]
            if isinstance(cur_type, list):
                print(f"Từ các hộp {type_of_box}:")
                for box in cur_type:
                    print("    Creation Time:", str(box[0]))
                    print("    Modification Time:", str(box[1]))
            else:
                print(f"Từ hộp {type_of_box}:")
                print("    Creation Time:", str(tkhd_c_n_m_time[type_of_box][0]))
                print("    Modification Time:", str(tkhd_c_n_m_time[type_of_box][1]))

        print("Thời gian lấy được từ hộp mdhd:")
        for type_of_box in mdhd_c_n_m_time:
            cur_type = tkhd_c_n_m_time[type_of_box]
            if isinstance(cur_type, list):
                print(f"Từ các hộp {type_of_box}:")
                for box in cur_type:
                    print("    Creation Time:", str(box[0]))
                    print("    Modification Time:", str(box[1]))
            else:
                print(f"Từ hộp {type_of_box}:")
                print("    Creation Time:", str(tkhd_c_n_m_time[type_of_box][0]))
                print("    Modification Time:", str(tkhd_c_n_m_time[type_of_box][1]))

    except Exception:
        print_exc()