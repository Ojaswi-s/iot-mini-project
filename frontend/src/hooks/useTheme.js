import { useUserProfile } from "./useUserProfile";

export function useTheme() {
  const { role, setRole } = useUserProfile();

  const toggleTheme = () => {
    setRole(role === "student" ? "teacher" : "student");
  };

  return {
    theme: role,
    isStudent: role === "student",
    isTeacher: role === "teacher",
    setTheme: setRole,
    toggleTheme,
  };
}
