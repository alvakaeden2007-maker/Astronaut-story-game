// Dialogue is written in a Data Table whose rows are FDialogueRow (create one with
// Add > Miscellaneous > Data Table > DialogueRow, or import Content/Examples/Dialogue_Example.json).
// Each row is one line; it either continues to NextRow or offers Choices. Rows and choices can set
// story flags, and choices can require a flag to appear.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "DialogueTypes.generated.h"

class USoundBase;

USTRUCT(BlueprintType)
struct FDialogueChoice
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FText Text;

	/** Row to jump to (empty = end the conversation). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName NextRow;

	/** Only offered when this flag is set (empty = always). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName RequiresFlag;

	/** Set when chosen (empty = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName SetsFlag;
};

USTRUCT(BlueprintType)
struct FDialogueRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FText Speaker;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue", meta = (MultiLine = true))
	FText Line;

	/** Optional voice-over for this line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	TObjectPtr<USoundBase> Voice = nullptr;

	/** Where to go when the player presses continue (ignored if there are choices; empty = end). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName NextRow;

	/** Set when this line is shown (empty = none). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	FName SetsFlag;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Dialogue")
	TArray<FDialogueChoice> Choices;
};
