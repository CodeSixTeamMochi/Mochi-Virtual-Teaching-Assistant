import { apiFetch } from "@/auth/iam";

export interface MochiResponse {
    transcription: string;
    mochiResponse: string;
    mood?: 'HAPPY' | 'CELEBRATING' | 'ENCOURAGING' | 'THINKING';

    speech_error?: {
    error_type: string;
    detected_speech: string;
    correction_given: string;
  } | null;
}

export interface ChatMessage {
    role: 'child' | 'mochi';
    text: string;
}

const API_BASE_URL = '/api';

export const chatWithMochi = async (audioBlob: Blob, history: ChatMessage[], activeStudentId: string) => {
    
    console.log("The ID being sent is:", activeStudentId);

    const formData = new FormData();
    formData.append("audio", audioBlob);
    formData.append("history", JSON.stringify(history));
    
    formData.append("student_id", activeStudentId);

    const response = await apiFetch('/api/chat-with-mochi', {
        method: 'POST',
        body: formData,
    });
    
    return response.json();
};

export const logSuccessfulCorrection = async (studentId: string, word: string) => {
    const response = await apiFetch(`${API_BASE_URL}/speech-assessments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            student_id: parseInt(studentId),
            score: 100,
            comments: `[MASTERED] Successfully corrected: '${word}'`
        })
    });
    if (!response.ok) {
        throw new Error('Failed to log success to database');
    }
    return await response.json();
};

export const logSpeechAssessment = async (studentId: string | number, score: number, details: string) => {
    try {
        const response = await apiFetch(`${API_BASE_URL}/speech-assessments`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json', 
            },
            body: JSON.stringify({
                student_id: Number(studentId),
                score: score,
                comments: details
            })
        });

        if (!response.ok) {
            throw new Error(`Failed to log score: ${response.statusText}`);
        }

        return await response.json();
    } catch (error) {
        console.error("Error logging speech assessment to database:", error);
        throw error;
    }
};

export const fetchDynamicPhonetics = async (word: string) => {
    try {
        const response = await apiFetch('/api/phonetics', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ word: word.toLowerCase() })
        });

        if (!response.ok) return null;
        return await response.json();
    } catch (error) {
        console.error("Failed to fetch dynamic phonetics:", error);
        return null;
    }
};