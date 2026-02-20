from misc import extract_mp4_metadata, print_metadata, print_metadata_box, find_box_pos, file_copy
from integrity_rules import check_integrity
from time_consistency_rules import check_time_consistency


if __name__ == "__main__":
    file_path = r"video_samples\D01_V_flat_move_0001.mp4"
    print("File:", file_path)

    metadata = extract_mp4_metadata(file_path)
    # print("\nStructure:")
    # print_metadata_box(metadata)
    # print("\nMetadata:")
    # print_metadata(metadata)

    # print(metadata["moov"]["mvhd"])
    # print(metadata["moov"]["trak"][0]["tkhd"])
    # print(metadata["moov"]["trak"][1]["tkhd"])
    # print(metadata["moov"]["trak"][0]["mdia"]["mdhd"])
    # print(metadata["moov"]["trak"][1]["mdia"]["mdhd"])
    # print(metadata["moov"]["trak"][0]["mdia"]["minf"]["stbl"]["stts"])

    # print("\nHashes: ")
    # print("MD5 hash:", md5_check(file_path))
    # print("SHA1 hash:", sha1_check(file_path))
    # print("SHA256 hash:", sha256_check(file_path))

    print("\nKiểm tra tính toàn vẹn\n\n")
    print(check_integrity(file_path, metadata))
    print("\nKiểm tra liên quan tới thời gian\n\n")
    print(check_time_consistency(metadata))

    # print(find_box_pos(file_path, "moof"))
    # print(check_trak_integrity(metadata))
    # print(check_moov_and_mdat_offset(file_path))
    # print(is_fragment(metadata))
    # print(check_box_min_size(metadata))

    # file_copy(file_path, "video_samples")
    # print("MD5 hash:", md5_check(file_path))
    # print("MD5 hash:", md5_check(r"video_samples\D01_V_flat_move_0001.mp4"))

