from click import Path, command, argument, option
from os import environ 
from misc import extract_mp4_metadata, extract_metadata_using_exiftool, print_only_true_rules
from integrity_rules import check_integrity, md5_check, sha1_check, sha256_check
from time_consistency_rules import check_time_consistency, print_time_metadata
from software_rules import check_software_tool
from exiftool_time import check_exiftool_time, print_exiftool_time_metadata
from gop_related import check_gop, print_I_frames_offset, print_bitrate
from rules_checklist import MASTER_CHECKLIST, TIME_RELATED, GOP_STUFF
from traceback import print_exc
from dotenv import load_dotenv


# Tải vào biến môi trường thông qua file .env
load_dotenv()
# Khai báo trước tránh bị lỗi
environ["VERBOSE"] = ""


@command()
@argument('file_path', type=Path(exists=True, dir_okay=False, readable=True))
@option('--hash', '-h', 'show_hash', is_flag=True, help="In mã băm (MD5, SHA1, SHA256) của file.")
@option('--time', '-t', 'show_time', is_flag=True, help="In chi tiết các trường thời gian trích xuất được.")
@option('--gop', '-g', 'show_gop', is_flag=True, help="In bitrate và offset thời gian của các I frame.")
@option('--verbose', '-v', 'verbose', is_flag=True, help="In verbose")
def main(file_path: str, show_hash: bool, show_time: bool, show_gop: bool, verbose: bool) -> None:
    """
    Thực hiện giám định file video MP4 để tìm kiếm dấu hiệu chỉnh sửa.

    FILE_PATH: Đường dẫn đến file video cần phân tích.
    """

    try:
        print("File:", file_path)

        metadata = extract_mp4_metadata(file_path)
        exiftool_metadata = extract_metadata_using_exiftool(file_path)

        if metadata is None or exiftool_metadata is None:
            print("Không thể trích xuất metadata, dừng phân tích.")
            return

        # Verbose
        if verbose:
            environ["VERBOSE"] = "T"

        NUM_OF_RULES = 0
        NUM_OF_RULES += check_integrity(file_path, metadata, MASTER_CHECKLIST)
        NUM_OF_RULES += check_time_consistency(metadata, MASTER_CHECKLIST, TIME_RELATED)
        NUM_OF_RULES += check_software_tool(exiftool_metadata, MASTER_CHECKLIST)
        NUM_OF_RULES += check_exiftool_time(file_path, MASTER_CHECKLIST, TIME_RELATED)
        NUM_OF_RULES += check_gop(file_path, MASTER_CHECKLIST, GOP_STUFF)


        print("\n\nKẾT QUẢ:")
        # In hash nếu có cờ -h
        if show_hash:
            print("\n\nMã băm: ")
            print("MD5 hash:", md5_check(file_path))
            print("SHA1 hash:", sha1_check(file_path))
            print("SHA256 hash:", sha256_check(file_path))

        # In thời gian nếu có cờ -t
        if show_time: 
            if not MASTER_CHECKLIST["time_consistency"]["no_time"][0]:
                print("\n\nChi tiết các trường thời gian:")
                if TIME_RELATED.get("MVHD_C_N_M_TIME"):
                    print("Thời gian lấy được qua phân tích trực tiếp file:")
                    print_time_metadata(TIME_RELATED["MVHD_C_N_M_TIME"], TIME_RELATED["TKHD_C_N_M_TIME"], TIME_RELATED["MDHD_C_N_M_TIME"])
                if TIME_RELATED.get("EXIFTOOL_METADATA"):
                    print_exiftool_time_metadata(TIME_RELATED["EXIFTOOL_METADATA"])
            else:
                print("\n\nKhông thể in ra trường thời gian do không trích xuất được.")
        
        # 
        if show_gop:
            print("\n")
            print_bitrate(GOP_STUFF["streams"])
            print_I_frames_offset(GOP_STUFF["frames"]["I"])

        # Luôn luôn in luật
        print(f"\n\nSố lần vi phạm luật: {NUM_OF_RULES}")
        print("Danh sách các loại luật vi phạm:")
        print_only_true_rules(MASTER_CHECKLIST)

    except FileNotFoundError:
        # Mặc dù click đã xử lý lỗi này, nhưng vẫn để phòng
        print("Không tìm thấy hoặc không mở được file.")
        return
    
    except Exception:
        print_exc()
        return


if __name__ == "__main__":
    main()