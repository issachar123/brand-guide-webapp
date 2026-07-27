export type FieldType = "text" | "textarea" | "color";

export interface ManifestField {
  id: string;
  label: string;
  example_text: string;
  field_type: FieldType;
  db_only: boolean;
  slide?: number;
}

export interface WizardStep {
  key: string;
  title: string;
  description: string;
  fields: ManifestField[];
}

export interface ManifestResponse {
  field_count: number;
  client_name_field_id: string;
  steps: WizardStep[];
}

export type ImageKey =
  | "cover_image"
  | "slide13_image1"
  | "slide13_image2"
  | "slide14_image1"
  | "slide14_image2";

export const REQUIRED_IMAGE_KEYS: ImageKey[] = [
  "slide13_image1",
  "slide13_image2",
  "slide14_image1",
  "slide14_image2",
];

export const ALL_IMAGE_KEYS: ImageKey[] = [
  "cover_image",
  ...REQUIRED_IMAGE_KEYS,
];

export interface ClientSummary {
  id: string;
  client_name: string;
  status: "draft" | "generated";
  is_template: boolean;
  template_name: string | null;
  source_client_id: string | null;
  answered_field_count: number;
  has_generated_file: boolean;
  created_at: string;
  updated_at: string;
}

export interface Client {
  id: string;
  client_name: string;
  status: "draft" | "generated";
  is_template: boolean;
  template_name: string | null;
  source_client_id: string | null;
  answers: Record<string, string>;
  image_paths: Partial<Record<ImageKey, string>>;
  last_generated_filename: string | null;
  created_at: string;
  updated_at: string;
}
