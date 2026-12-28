#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "StudyBirthday.generated.h"

UCLASS()
class RE01_API UStudyBirthday : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()

public:
    // A person turning 18 in 2020 was born in 2002, a non-leap year.
    UFUNCTION(BlueprintPure, Category="Study")
    static FString BirthdayCode(int32 DayIndex)
    {
        const FDateTime Date = FDateTime(2002, 1, 1) + FTimespan::FromDays(FMath::Clamp(DayIndex, 0, 364));
        return FString::Printf(TEXT("%02d%02d02"), Date.GetMonth(), Date.GetDay());
    }

    UFUNCTION(BlueprintPure, Category="Study")
    static FText BirthdayStamp(const FString& Code)
    {
        return FText::AsCultureInvariant(Code.Left(2) + TEXT("/") + Code.Mid(2,2) + TEXT("/20"));
    }
};
