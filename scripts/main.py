from misc import extract_mp4_metadata, print_metadata, print_metadata_box
from json import dumps


if __name__ == "__main__":
    metadata = extract_mp4_metadata(r"video_samples\test_OBS.mp4")
    print_metadata_box(metadata)
    #print_metadata(metadata["moov"]["udta"]["meta"]["ilst"])