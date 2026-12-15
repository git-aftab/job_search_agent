"use client";

import { useEffect, useState, useCallback } from "react";
import { fetchProfile, saveProfile, uploadResume, type Profile } from "@/lib/api";
import { TagInput } from "@/components/tag-input";
import { Upload, Save, CheckCircle, Loader2, FileText } from "lucide-react";

const ROLE_OPTIONS = ["Backend", "Frontend", "Full Stack", "Data Science", "DevOps", "ML/AI", "Mobile", "QA"];
const EXP_OPTIONS = ["fresher", "0-1 years", "1-2 years"];

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile>({
    skills: [],
    roles: [],
    experience_level: "fresher",
    locations: [],
    exclude_keywords: ["paid training", "registration fee", "security deposit"],
  });
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    fetchProfile().then((p) => {
      if (p) setProfile(p);
      setLoaded(true);
    }).catch(() => setLoaded(true));
  }, []);

  async function handleSave() {
    setSaving(true);
    await saveProfile(profile);
    setSaving(false);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  }

  async function handleResume(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const parsed = await uploadResume(file);
      if (parsed) {
        setProfile((prev) => ({
          ...prev,
          skills: [...new Set([...prev.skills, ...parsed.skills])],
          roles: [...new Set([...prev.roles, ...parsed.roles])],
          experience_level: parsed.experience_level || prev.experience_level,
          locations: [...new Set([...prev.locations, ...parsed.locations])],
        }));
      }
    } catch (err: any) {
      alert(err.message || "Resume parsing failed");
    }
    setUploading(false);
  }

  function toggleRole(role: string) {
    setProfile((prev) => ({
      ...prev,
      roles: prev.roles.includes(role)
        ? prev.roles.filter((r) => r !== role)
        : [...prev.roles, role],
    }));
  }

  if (!loaded) {
    return <div className="text-center py-12 text-gray-500">Loading...</div>;
  }

  return (
    <div className="max-w-2xl">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Profile Setup</h2>
        <p className="text-gray-500 mt-1">Tell us about yourself so we can find the best jobs for you</p>
      </div>

      <div className="space-y-6">
        {/* Resume Upload */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <h3 className="text-sm font-semibold text-gray-900 mb-3 flex items-center gap-2">
            <FileText size={16} />
            Resume Upload (Optional)
          </h3>
          <p className="text-sm text-gray-500 mb-3">Upload your resume PDF to auto-fill your profile</p>
          <label className="inline-flex items-center gap-2 px-4 py-2.5 bg-gray-50 border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-100 cursor-pointer transition-colors">
            {uploading ? <Loader2 size={16} className="animate-spin" /> : <Upload size={16} />}
            {uploading ? "Parsing..." : "Upload PDF"}
            <input type="file" accept=".pdf" onChange={handleResume} className="hidden" disabled={uploading} />
          </label>
        </div>

        {/* Skills */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <label className="block text-sm font-semibold text-gray-900 mb-2">Skills</label>
          <p className="text-sm text-gray-500 mb-2">Programming languages, frameworks, and tools you know</p>
          <TagInput
            tags={profile.skills}
            onChange={(skills) => setProfile((p) => ({ ...p, skills }))}
            placeholder="e.g. React, Node.js, Python..."
          />
        </div>

        {/* Roles */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <label className="block text-sm font-semibold text-gray-900 mb-2">Preferred Roles</label>
          <div className="flex flex-wrap gap-2">
            {ROLE_OPTIONS.map((role) => (
              <button
                key={role}
                onClick={() => toggleRole(role)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                  profile.roles.includes(role)
                    ? "bg-blue-600 text-white"
                    : "bg-gray-100 text-gray-700 hover:bg-gray-200"
                }`}
              >
                {role}
              </button>
            ))}
          </div>
        </div>

        {/* Experience Level */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <label className="block text-sm font-semibold text-gray-900 mb-2">Experience Level</label>
          <div className="flex gap-3">
            {EXP_OPTIONS.map((level) => (
              <label key={level} className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="experience"
                  checked={profile.experience_level === level}
                  onChange={() => setProfile((p) => ({ ...p, experience_level: level }))}
                  className="text-blue-600"
                />
                <span className="text-sm capitalize">{level}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Locations */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <label className="block text-sm font-semibold text-gray-900 mb-2">Preferred Locations</label>
          <TagInput
            tags={profile.locations}
            onChange={(locations) => setProfile((p) => ({ ...p, locations }))}
            placeholder="e.g. India, Remote, Bangalore..."
          />
        </div>

        {/* Exclude Keywords */}
        <div className="bg-white rounded-xl border border-gray-200 p-5">
          <label className="block text-sm font-semibold text-gray-900 mb-2">Exclude Keywords</label>
          <p className="text-sm text-gray-500 mb-2">Jobs containing these will be filtered out</p>
          <TagInput
            tags={profile.exclude_keywords}
            onChange={(exclude_keywords) => setProfile((p) => ({ ...p, exclude_keywords }))}
            placeholder="e.g. paid training, 5+ years..."
          />
        </div>

        {/* Save */}
        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 px-6 py-2.5 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
        >
          {saving ? <Loader2 size={16} className="animate-spin" /> : saved ? <CheckCircle size={16} /> : <Save size={16} />}
          {saving ? "Saving..." : saved ? "Saved!" : "Save Profile"}
        </button>
      </div>
    </div>
  );
}
