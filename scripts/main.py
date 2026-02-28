from sys import argv
from misc import extract_mp4_metadata, extract_metadata_using_exiftool, print_only_true_rules
from integrity_rules import check_integrity, md5_check, sha1_check, sha256_check
from time_consistency_rules import check_time_consistency, print_time_metadata
from software_rules import check_software_tool
from exiftool_time import check_exiftool_time, print_exiftool_time_metadata
from rules_checklist import MASTER_CHECKLIST, TIME_RELATED
from traceback import print_exc


if __name__ == "__main__":
    try:
        if len(argv) < 2:
            print("Làm ơn hãy truyền đường dẫn file vào!")
            print(f"Cách dùng: python {argv[0]} đường_dẫn_đến_file")
            exit(1)

        file_path = argv[1]
        with open(file_path, "r") as f:
            pass

        print("File:", file_path)

        metadata = extract_mp4_metadata(file_path)
        exiftool_metadata = extract_metadata_using_exiftool(file_path)

        NUM_OF_RULES = 0
        NUM_OF_RULES += check_integrity(file_path, metadata, MASTER_CHECKLIST)
        NUM_OF_RULES += check_time_consistency(metadata, MASTER_CHECKLIST, TIME_RELATED)
        NUM_OF_RULES += check_software_tool(exiftool_metadata, MASTER_CHECKLIST)
        NUM_OF_RULES += check_exiftool_time(file_path, MASTER_CHECKLIST, TIME_RELATED)


        print("\n\nMã băm: ")
        print("MD5 hash:", md5_check(file_path))
        print("SHA1 hash:", sha1_check(file_path))
        print("SHA256 hash:", sha256_check(file_path))
        print("\nTrường thời gian lấy được:\n")
        print_time_metadata(TIME_RELATED["MVHD_C_N_M_TIME"], TIME_RELATED["TKHD_C_N_M_TIME"], TIME_RELATED["MDHD_C_N_M_TIME"])
        print_exiftool_time_metadata(TIME_RELATED["EXIFTOOL_METADATA"])
        print(f"\nSố lần vi phạm luật: {NUM_OF_RULES}")
        print("Danh sách các loại luật vi phạm:")
        print_only_true_rules(MASTER_CHECKLIST)

    except FileNotFoundError:
        print("Không mở được file")
    
    except Exception:
        print_exc()