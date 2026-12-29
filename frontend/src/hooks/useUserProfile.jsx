import { createContext, useContext, useEffect, useState } from "react";
import PropTypes from "prop-types";

const UserProfileContext = createContext(null);

const STORAGE_KEY = "ai_notes_user_profile";

function loadInitialProfile() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      return {
        role: parsed.role === "teacher" ? "teacher" : "student",
        readingLevel: parsed.readingLevel || "standard",
      };
    }
  } catch {
    // Fall back to defaults if storage is unavailable
  }
  return { role: "student", readingLevel: "standard" };
}

export function UserProfileProvider({ children }) {
  const [profile, setProfile] = useState(loadInitialProfile);

  useEffect(() => {
    document.body.setAttribute("data-theme", profile.role);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
    } catch {
      // Ignore storage write errors
    }
  }, [profile]);

  const setRole = (role) => {
    setProfile((prev) => ({
      ...prev,
      role: role === "teacher" ? "teacher" : "student",
    }));
  };

  const setReadingLevel = (readingLevel) => {
    setProfile((prev) => ({ ...prev, readingLevel }));
  };

  return (
    <UserProfileContext.Provider
      value={{
        role: profile.role,
        readingLevel: profile.readingLevel,
        setRole,
        setReadingLevel,
      }}
    >
      {children}
    </UserProfileContext.Provider>
  );
}

UserProfileProvider.propTypes = {
  children: PropTypes.node.isRequired,
};

export function useUserProfile() {
  const ctx = useContext(UserProfileContext);
  if (!ctx) {
    throw new Error("useUserProfile must be used within a UserProfileProvider.");
  }
  return ctx;
}
