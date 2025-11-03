"use client";
import React, { useState } from "react";

export default function HomePage() {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  // ✅ When user selects an audio file
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  // ✅ When "Execute" is clicked
  const handleAnalyze = async () => {
    if (!file) {
      alert("Please upload an audio file first!");
      return;
    }

    setLoading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      // ✅ Correct backend endpoint
      const response = await fetch("http://127.0.0.1:8000/analyze", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error("Backend error: " + response.status);
      }

      // ✅ Get and safely parse JSON result
      const data = await response.json();

      // If Gemini returns full text, try to parse JSON part only
      let parsed = data.result;
      try {
        parsed = JSON.parse(data.result);
      } catch (err) {
        console.warn("Could not parse JSON result, showing raw output");
      }

      setResult(parsed);
    } catch (error) {
      console.error(error);
      alert("❌ Error connecting to backend. Please check server logs.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="flex flex-col items-center justify-center min-h-screen bg-gradient-to-br from-gray-900 via-blue-900 to-black p-6">
      <h1 className="text-4xl font-extrabold mb-8 text-white tracking-wide">
        AMD Audio Detector
      </h1>

      <div className="bg-white/10 backdrop-blur-lg border border-white/20 shadow-2xl rounded-2xl p-8 w-full max-w-lg text-center">
        <input
          type="file"
          accept="audio/*"
          onChange={handleFileChange}
          className="mb-6 border border-gray-400 bg-white/80 rounded-lg p-2 w-full text-gray-800"
        />

        <button
          onClick={handleAnalyze}
          disabled={loading}
          className={`px-6 py-2 rounded-lg text-white font-semibold w-full ${
            loading
              ? "bg-gray-500 cursor-not-allowed"
              : "bg-blue-600 hover:bg-blue-700 transition-all duration-200"
          }`}
        >
          {loading ? "Analyzing..." : "Execute"}
        </button>

        {result && (
          <div className="mt-8 text-left bg-black/50 text-white p-5 rounded-xl shadow-inner">
            <h2 className="text-xl font-semibold mb-3 text-blue-300">
              Analysis Result:
            </h2>
            {typeof result === "string" ? (
              <p>{result}</p>
            ) : (
              <>
                <p>
                  <strong>Voice Type:</strong>{" "}
                  {result.label || result.voice_type || "N/A"}
                </p>
                <p>
                  <strong>Tone:</strong> {result.tone || "N/A"}
                </p>
                <p>
                  <strong>Confidence:</strong>{" "}
                  {result.confidence
                    ? `${(result.confidence * 100).toFixed(1)}%`
                    : "N/A"}
                </p>
                <p className="mt-2">
                  <strong>Reason:</strong> {result.reason || "—"}
                </p>
              </>
            )}
          </div>
        )}
      </div>
    </main>
  );
}
