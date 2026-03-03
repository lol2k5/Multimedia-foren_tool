from typing import Any
from misc import extract_metadata_using_ffprobe, print_v
from collections import defaultdict
from traceback import print_exc


def check_gop(file_path: str, checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]], var: Any) -> int:
    """
    Kiểm tra tính khả nghi qua khoảng cách các frame

    :param file_path: Đường dẫn đến file
    :type file_path: str
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str]  |  dict[str, list[bool, str]]]
    :param var: 1 biến môi trường nào đó, phục vụ cho việc thể hiện kết quả
    :type var: Any
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        SCORE = 0

        # Thực hiện trích xuất
        ffprobe_metadata = extract_metadata_using_ffprobe(file_path)
        if not ffprobe_metadata:
            print_v("Không trích xuất được metadata qua ffprobe.")
            return 0
        
        # Gán lại vào biến môi trường
        var["streams"] = ffprobe_metadata["streams"]
        var["frames"] = ffprobe_metadata["frames"]

        SCORE += check_I_frames(ffprobe_metadata["frames"]["I"], checklist)
        if ffprobe_metadata["frames"]["has_B"]:
            print_v("Có B frame")
            SCORE += 1

        return SCORE

    except Exception:
        print_exc()
        return 0


def check_I_frames(I_frames_offset: list[float], checklist: dict[str, list[bool, str] | dict[str, list[bool, str]]]) -> int:
    """
    Kiểm tra khoảng các giữa các I frame
    nếu chúng cách đều nhau là có dấu hiện chỉ sửa


    :param I_frames_offset: Các offset theo thứ tự tăng dần
    :type I_frames_offset: list[float]
    :param checklist: checklist hiện tại
    :type checklist: dict[str, list[bool, str]  |  dict[str, list[bool, str]]]
    :return: Số điểm nghi ngờ
    :rtype: int
    """

    try:
        num_of_I_frames = len(I_frames_offset)
        if num_of_I_frames > 1:
            unique_diff = set()

            for i in range(num_of_I_frames - 1):
                diff = I_frames_offset[i + 1] - I_frames_offset[i]
                if diff < 0:
                    print_v("")

                unique_diff.add(diff)

            print_v(f"Khoảng cách độc nhất giữa các I frames: {unique_diff}")
            if len(unique_diff) > 1:
                print_v("Khoảng cách giữa các I frames không đều, có vẻ an toàn")
                return 0
            else:
                print_v("Khoảng cách giữa các I frames là khá đều, có dấu hiện chỉnh sửa")
                checklist["software"]["i_frames_diff"][0] = True
                return 1
        
        else:
            print_v("Chỉ có 1 frame I, vô lý?")
            return 0

    except Exception:
        print_exc
        return 0
    

def print_bitrate(bitrates: defaultdict[str, list[float]]) -> None:
    """
    In bitrate

    :param bitrates: bitrate lấy được
    :type bitrates: defaultdict[str, list[float]]
    """

    try:
        print("Bitrate trích xuất được:")
        for type in bitrates:
            if len(bitrates[type]) > 1:
                count = 1
                for bitrate in bitrates[type]:
                    print(f"    {type} #{count}: {(bitrate / 1_000_000):.03f} Mbps")
                    count += 1
            else:
                print(f"    {type}: {(bitrates[type][0] / 1_000_000):.03f} Mbps")

    except Exception:
        print_exc()


def print_I_frames_offset(I_frames_offset: list[float]) -> None:
    """
    In I frames

    :param I_frames_offset: Tập hợp các offset
    :type I_frames_offset: list[float]
    """

    try:
        print("I frame trích xuất được:")
        if not I_frames_offset:
            print("    Không có I-frame nào được tìm thấy.")
            return

        for i, offset in enumerate(I_frames_offset):
            print(f"    Frame #{i + 1}: {offset:.3f}s")

    except Exception:
        print_exc()