from misc import extract_mp4_metadata, print_metadata, print_metadata_box
from json import dumps


if __name__ == "__main__":
    metadata = extract_mp4_metadata(r"video_samples\test_OBS.mp4")
    # print("Sơ đồ các box:")
    # print_metadata_box(metadata)
    # print("Metadata:")
    # print_metadata(metadata)

    print(metadata['moov']['mvhd'])
    print(metadata['moov']['trak'][0]["tkhd"])
    print(metadata['moov']['trak'][1]["tkhd"])
    print(metadata['moov']['trak'][0]["mdia"]["mdhd"])
    print(metadata['moov']['trak'][1]["mdia"]["mdhd"])