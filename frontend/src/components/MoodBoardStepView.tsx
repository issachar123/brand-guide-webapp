"use client";

import { ALL_IMAGE_KEYS, ImageKey } from "@/lib/types";
import ImageDropzone from "./ImageDropzone";

interface MoodBoardStepViewProps {
  existingUrls: Partial<Record<ImageKey, string>>;
  localFiles: Partial<Record<ImageKey, File>>;
  uploadingKeys: Set<ImageKey>;
  onSelect: (key: ImageKey, file: File) => void;
}

const LABELS: Record<ImageKey, { label: string; hint?: string; required: boolean }> = {
  cover_image: {
    label: "Cover Photo",
    hint: "Replaces the background photo on the title slide. Optional -- leave blank to keep the template's default photo.",
    required: false,
  },
  slide13_image1: { label: "Mood Board A -- Image 1", required: true },
  slide13_image2: { label: "Mood Board A -- Image 2", required: true },
  slide14_image1: { label: "Mood Board B -- Image 1", required: true },
  slide14_image2: { label: "Mood Board B -- Image 2", required: true },
};

export default function MoodBoardStepView({
  existingUrls,
  localFiles,
  uploadingKeys,
  onSelect,
}: MoodBoardStepViewProps) {
  return (
    <div className="flex flex-col gap-8">
      <ImageDropzone
        label={LABELS.cover_image.label}
        hint={LABELS.cover_image.hint}
        existingUrl={existingUrls.cover_image}
        localFile={localFiles.cover_image}
        uploading={uploadingKeys.has("cover_image")}
        onSelect={(f) => onSelect("cover_image", f)}
      />

      <div>
        <p className="mb-3 text-sm font-semibold text-slate-800">
          Mood Board A (slide 13)
        </p>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {(["slide13_image1", "slide13_image2"] as ImageKey[]).map((key) => (
            <ImageDropzone
              key={key}
              label={LABELS[key].label.split(" -- ")[1]}
              required
              existingUrl={existingUrls[key]}
              localFile={localFiles[key]}
              uploading={uploadingKeys.has(key)}
              onSelect={(f) => onSelect(key, f)}
            />
          ))}
        </div>
      </div>

      <div>
        <p className="mb-3 text-sm font-semibold text-slate-800">
          Mood Board B (slide 14)
        </p>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {(["slide14_image1", "slide14_image2"] as ImageKey[]).map((key) => (
            <ImageDropzone
              key={key}
              label={LABELS[key].label.split(" -- ")[1]}
              required
              existingUrl={existingUrls[key]}
              localFile={localFiles[key]}
              uploading={uploadingKeys.has(key)}
              onSelect={(f) => onSelect(key, f)}
            />
          ))}
        </div>
      </div>
    </div>
  );
}

export { ALL_IMAGE_KEYS };
