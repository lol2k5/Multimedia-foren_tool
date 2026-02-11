from misc import extract_mp4_metadata, print_metadata, print_metadata_box
from integrity_rules import md5_check, sha1_check, sha256_check
from time_consistency_rules import check_time_consistency


if __name__ == "__main__":
    file_path = r"video_samples\test_OBS.mp4"
    print("File:", file_path)

    metadata = extract_mp4_metadata(file_path)
    print("\nStructure:")
    print_metadata_box(metadata)
    print("\nMetadata:")
    print_metadata(metadata)

    print(metadata["moov"]["mvhd"])
    print(metadata["moov"]["trak"][0]["tkhd"])
    print(metadata["moov"]["trak"][1]["tkhd"])
    print(metadata["moov"]["trak"][0]["mdia"]["mdhd"])
    print(metadata["moov"]["trak"][1]["mdia"]["mdhd"])

    # print("\nHashes: ")
    # print("MD5 hash:", md5_check(file_path))
    # print("SHA1 hash:", sha1_check(file_path))
    # print("SHA256 hash:", sha256_check(file_path))

    # check_time_consistency(metadata)