package com.ats.prompt_service.service;

import com.cloudinary.Cloudinary;
import com.cloudinary.utils.ObjectUtils;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.Map;

@Service
public class CloudinaryService {

    private final Cloudinary cloudinary;

    public CloudinaryService(Cloudinary cloudinary) {
        this.cloudinary = cloudinary;
    }

    /**
     * Uploads a file to Cloudinary.
     *
     * @param file multipart file to upload
     * @return upload response returned by Cloudinary
     * @throws IOException if the upload fails
     */
    public Map<?, ?> uploadFile(MultipartFile file) throws IOException {

        return cloudinary.uploader().upload(
                file.getBytes(),
                ObjectUtils.asMap("resource_type", "auto")
        );
    }

    /**
     * Deletes a file from Cloudinary.
     *
     * @param publicId Cloudinary public ID
     * @return deletion response returned by Cloudinary
     * @throws IOException if deletion fails
     */
    public Map<?, ?> deleteFile(String publicId) throws IOException {

        return cloudinary.uploader().destroy(
                publicId,
                ObjectUtils.emptyMap()
        );
    }
}