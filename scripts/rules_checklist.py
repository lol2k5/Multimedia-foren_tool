

MASTER_CHECKLIST = {
    "integrity": {
        "trak_integrity": {
            "no_stsz_box": [False, "Không có box stsz trong 1 hoặc nhiều box trak."],
            "no_mdhd_box": [False, "Không có box mdhd trong 1 hoặc nhiều box mdia."],
            "no_hdlr_box": [False, "Không có box hdlr trong 1 hoặc nhiều box mdia."],
            "no_minf_box": [False, "Không có box minf trong 1 hoặc nhiều box mdia."],
            "no_vmhd_smhd_header": [False, "Không có trường vmhd hoặc smhd phù hợp trong box minf."],
            "no_dref_box": [False, "Không có box dref trong 1 hoặc nhiều box dinf."],
            "no_st-ist": [False, "Không tồn tại 1 hoặc nhiều trong các box stsd, stts, stsc, stsz, stco (co64)."]
        },

        "moov_and_mdat_pos": [False, "Box moov nằm trước mdat, có dấu hiệu đóng gói lại."],
        "is_fragment": [False, "Có tồn tại box moof, phát hiện phân mảnh."],
        "lower_than_min_size": [False, "Có tồn tại box có độ lớn nhỏ hơn độ lớn nhỏ nhất được phép của nó."],
        # "weird_udta_size": [False, "Size udta không hợp lý, có nghi vấn."]
    },

    "time_consistency": {
        "no_time": [False, "Không trích xuất được thời gian."],
        "c_n_m_time_in_same_box": [False, "Có box tồn tại sự khác biệt lớn giữa 2 trường creation time và modification time."],
        "cross_check_c_n_m": {
            "mvhd_and_tkhd": [False, "creation time giữa mvhd và tkhd có sự khác biệt, hoặc là có thay đổi ở mvhd, có dấu hiệu bị đóng gói lại."],
            "tkhd_and_mdhd": [False, "creation time giữa tkhd và mdhd có sự khác biệt, có dấu hiệu của công cụ chỉnh sửa nhanh."],
            "mvhd_and_mdhd": [False, "creation time giữa mvhd và mdhd có sự khác biệt, thay đổi ở mdhd, hoặc là ở mvhd."],
        },
        "duration_samples_and_mvhd": [False, "Có cách biệt về duration giữa mvhd và 1 hoặc nhiều duration sample, có dấu hiệu cắt xén ẩu (Truncated/Trimmed)"],
        "exiftool_time_discrepancy": [False, "Phát hiện sự không nhất quán giữa các trường thời gian do exiftool trích xuất, có dấu hiệu chỉnh sửa."],
    },

    "software": {
        "no_GPS": [False, "Video được tải từ trên mạng về hoặc bị chỉnh sửa loại bỏ metadata về GPS."],
        "timezone": [False, "Có sự khác nhau giữa timezone khi so sánh metadata về địa chí địa lý và thời điểm khởi tạo trong video."],
        "major_brand": [False, "Có thể có sửa đổi ở trường Major_brand."],
        "compatible_brands": [False, "Có thể có sửa đổi ở trường Compatible_brands."],
        "have_encoder": [False, "Phát hiện có trường Encoder, có dấu hiệu chỉnh sửa."],
        "mvhd_timescale": [False, "Phát hiện bất thường ở trường Timescale trong hộp mvhd, rất có thể video đã bị render/mux bởi các công cụ chỉnh sửa."],
        "media_language": [False, "Có tồn tại trường media language."],
        "suspicious_fps": [False, "Nghi vấn bị chỉnh sửa fps."],
        "i_frames_diff": [False, "Khoảng cách giữa các I frames vào khoảng nghi ngờ có dấu hiệu chỉnh sửa"],
        "has_B_frames" : [False, "Phát hiện sự xuất hiện của B frame, có dấu hiệu chỉnh sửa"],
    }
}

TIME_RELATED = {
    "MVHD_C_N_M_TIME": None,
    "TKHD_C_N_M_TIME": None,
    "MDHD_C_N_M_TIME": None,
    "EXIFTOOL_METADATA": None,
}

GOP_STUFF = {
    "streams": None,
    "frames": None,
}
